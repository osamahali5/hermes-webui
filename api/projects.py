"""Project milestone + issue store for the Hermes WebUI.

Milestones and issues are the *delivery* layer on top of the existing Projects
catalog. The catalog itself (``projects.json``) stays the canonical record of
which projects exist — see ``api.models.load_projects`` / ``save_projects`` and
``PROJECTS_CATALOG_LOCK``. This module only owns the relational rows that hang
off a project and would be unwieldy as JSON sidecar entries: milestones and
issues.

Storage
-------
A dedicated SQLite file, ``STATE_DIR / "webui.db"``. Deliberately NOT the
agent's ``state.db``: that file is owned by the Hermes agent and the WebUI
opens it **read-only** (``file:...?mode=ro``), so writing our tables into it
would corrupt the agent's schema contract. Living next to ``projects.json`` in
``STATE_DIR`` keeps the two stores in the same durable directory, so a
redeploy that preserves state preserves both.

Design notes
------------
* No migration framework exists in this repo, so the schema is bootstrapped
  with ``CREATE TABLE IF NOT EXISTS`` on first use. Bootstrapping is idempotent
  and cheap (one ``PRAGMA user_version`` fast-path after the first call).
* ``project_id`` values are the opaque 12-char hex strings minted by the
  catalog. We never mint project ids here — an orphan row (project later
  deleted) is pruned by the caller, and reads tolerate it.
* Every write goes through :func:`_connect` which sets WAL + a busy timeout so
  the ThreadingHTTPServer can serve concurrent requests without ``database is
  locked`` flakes.
* A single module-level lock serialises schema bootstrap; row mutations rely on
  SQLite's own transaction locking (WAL) rather than a Python lock, so a slow
  write never blocks a read.
"""

from __future__ import annotations

import logging
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Iterable, Optional

from api.config import STATE_DIR

logger = logging.getLogger(__name__)

# ── Paths & constants ────────────────────────────────────────────────────────

WEBUI_DB_FILE = STATE_DIR / "webui.db"

# Issue statuses form a closed set so the Kanban board's columns are stable and
# a PATCH can be validated without consulting the UI. Keep in sync with the
# board columns in static/panels.js.
ISSUE_STATUSES = ("open", "in_progress", "done")
ISSUE_PRIORITIES = ("low", "medium", "high", "urgent")
MILESTONE_STATUSES = ("open", "closed")

MAX_TITLE_LEN = 256
MAX_BODY_LEN = 20000
MAX_LABELS = 32
MAX_SLUG_LEN = 64

_SCHEMA_VERSION = 1

_bootstrap_lock = threading.Lock()
_bootstrapped = False


def _db_path() -> Path:
    """Resolve the webui.db path at call time (STATE_DIR is import-time fixed,
    but resolving lazily keeps tests that monkeypatch STATE_DIR working)."""
    try:
        from api import config as _config  # local import: tests patch this module attr

        return Path(getattr(_config, "STATE_DIR", STATE_DIR)) / "webui.db"
    except Exception:
        return WEBUI_DB_FILE


def _connect() -> sqlite3.Connection:
    """Open webui.db with WAL + busy timeout and ensure the schema exists."""
    path = _db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection) -> None:
    """Idempotent schema bootstrap. Fast-path on ``PRAGMA user_version``."""
    global _bootstrapped
    if _bootstrapped:
        return
    with _bootstrap_lock:
        if _bootstrapped:
            return
        cur = conn.execute("PRAGMA user_version")
        row = cur.fetchone()
        current = int(row[0]) if row else 0
        if current < _SCHEMA_VERSION:
            _create_schema(conn)
            conn.execute(f"PRAGMA user_version={_SCHEMA_VERSION}")
            conn.commit()
        _bootstrapped = True


def _create_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS milestones (
            id           TEXT PRIMARY KEY,
            project_id   TEXT NOT NULL,
            title        TEXT NOT NULL,
            description  TEXT NOT NULL DEFAULT '',
            due_date     TEXT,
            status       TEXT NOT NULL DEFAULT 'open',
            position     INTEGER NOT NULL DEFAULT 0,
            created_at   REAL NOT NULL,
            updated_at   REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_milestones_project
            ON milestones(project_id, position, created_at);

        CREATE TABLE IF NOT EXISTS issues (
            id           TEXT PRIMARY KEY,
            project_id   TEXT NOT NULL,
            milestone_id TEXT,
            title        TEXT NOT NULL,
            body         TEXT NOT NULL DEFAULT '',
            status       TEXT NOT NULL DEFAULT 'open',
            priority     TEXT NOT NULL DEFAULT 'medium',
            labels       TEXT NOT NULL DEFAULT '[]',
            position     INTEGER NOT NULL DEFAULT 0,
            created_at   REAL NOT NULL,
            updated_at   REAL NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_issues_project
            ON issues(project_id, status, position, created_at);
        CREATE INDEX IF NOT EXISTS idx_issues_milestone
            ON issues(milestone_id);
        """
    )


# ── Validation helpers ───────────────────────────────────────────────────────

def _now() -> float:
    return time.time()


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _is_safe_project_id(pid: Any) -> bool:
    """A project_id is a non-empty, path-safe token (hex from the catalog).

    We don't require hex specifically — the catalog mints ``uuid4().hex[:12]``
    today but the contract is "opaque string"; we only reject values that could
    not be a row key or that look like a traversal attempt.
    """
    if not isinstance(pid, str) or not pid:
        return False
    if len(pid) > 128:
        return False
    return all(c.isalnum() or c in "-_" for c in pid)


def _clean_title(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        raise ValueError("title required")
    return text[:MAX_TITLE_LEN]


def _clean_body(value: Any) -> str:
    return str(value or "")[:MAX_BODY_LEN]


def _clean_labels(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        raw: Iterable[Any] = value.split(",")
    elif isinstance(value, (list, tuple)):
        raw = value
    else:
        raise ValueError("labels must be a list or comma-separated string")
    out: list[str] = []
    for item in raw:
        label = str(item).strip()[:64]
        if label and label not in out:
            out.append(label)
        if len(out) >= MAX_LABELS:
            break
    return out


def _coerce_status(value: Any, allowed: tuple[str, ...], default: str) -> str:
    status = str(value or "").strip().lower()
    if not status:
        return default
    if status not in allowed:
        raise ValueError(f"status must be one of: {', '.join(allowed)}")
    return status


def _row_to_milestone(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "title": row["title"],
        "description": row["description"],
        "due_date": row["due_date"],
        "status": row["status"],
        "position": row["position"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _row_to_issue(row: sqlite3.Row) -> dict[str, Any]:
    import json as _json

    try:
        labels = _json.loads(row["labels"]) if row["labels"] else []
    except Exception:
        labels = []
    return {
        "id": row["id"],
        "project_id": row["project_id"],
        "milestone_id": row["milestone_id"],
        "title": row["title"],
        "body": row["body"],
        "status": row["status"],
        "priority": row["priority"],
        "labels": labels,
        "position": row["position"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


# ── Milestones ───────────────────────────────────────────────────────────────

def list_milestones(project_id: str) -> list[dict[str, Any]]:
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT * FROM milestones WHERE project_id=? "
            "ORDER BY position ASC, created_at ASC",
            (project_id,),
        ).fetchall()
        return [_row_to_milestone(r) for r in rows]
    finally:
        conn.close()


def create_milestone(
    project_id: str,
    *,
    title: Any,
    description: Any = "",
    due_date: Any = None,
    status: Any = None,
) -> dict[str, Any]:
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    clean_title = _clean_title(title)
    clean_status = _coerce_status(status, MILESTONE_STATUSES, "open")
    due = str(due_date).strip()[:32] if due_date else None
    now = _now()
    mid = _new_id()
    conn = _connect()
    try:
        with conn:  # transaction
            pos_row = conn.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 AS next FROM milestones "
                "WHERE project_id=?",
                (project_id,),
            ).fetchone()
            position = int(pos_row["next"]) if pos_row else 0
            conn.execute(
                "INSERT INTO milestones "
                "(id, project_id, title, description, due_date, status, position, "
                " created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    mid,
                    project_id,
                    clean_title,
                    _clean_body(description),
                    due,
                    clean_status,
                    position,
                    now,
                    now,
                ),
            )
        row = conn.execute("SELECT * FROM milestones WHERE id=?", (mid,)).fetchone()
        return _row_to_milestone(row)
    finally:
        conn.close()


def update_milestone(
    project_id: str, milestone_id: str, fields: dict[str, Any]
) -> Optional[dict[str, Any]]:
    if not _is_safe_project_id(project_id) or not isinstance(milestone_id, str):
        raise ValueError("invalid id")
    conn = _connect()
    try:
        existing = conn.execute(
            "SELECT * FROM milestones WHERE id=? AND project_id=?",
            (milestone_id, project_id),
        ).fetchone()
        if not existing:
            return None
        updates: dict[str, Any] = {}
        if "title" in fields:
            updates["title"] = _clean_title(fields["title"])
        if "description" in fields:
            updates["description"] = _clean_body(fields["description"])
        if "due_date" in fields:
            due = fields["due_date"]
            updates["due_date"] = str(due).strip()[:32] if due else None
        if "status" in fields:
            updates["status"] = _coerce_status(
                fields["status"], MILESTONE_STATUSES, existing["status"]
            )
        if "position" in fields:
            try:
                updates["position"] = int(fields["position"])
            except (TypeError, ValueError):
                raise ValueError("position must be an integer") from None
        updates["updated_at"] = _now()
        assignments = ", ".join(f"{k}=?" for k in updates)
        with conn:
            conn.execute(
                f"UPDATE milestones SET {assignments} WHERE id=? AND project_id=?",
                (*updates.values(), milestone_id, project_id),
            )
        row = conn.execute("SELECT * FROM milestones WHERE id=?", (milestone_id,)).fetchone()
        return _row_to_milestone(row)
    finally:
        conn.close()


def reorder_milestones(project_id: str, ordered_ids: list[str]) -> list[dict[str, Any]]:
    """Persist an explicit ordering. Unknown ids are ignored; unlisted rows keep
    their relative order after the listed ones."""
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    if not isinstance(ordered_ids, list):
        raise ValueError("ordered_ids must be a list")
    conn = _connect()
    try:
        with conn:
            pos = 0
            for mid in ordered_ids:
                if not isinstance(mid, str):
                    continue
                cur = conn.execute(
                    "UPDATE milestones SET position=?, updated_at=? "
                    "WHERE id=? AND project_id=?",
                    (pos, _now(), mid, project_id),
                )
                if cur.rowcount:
                    pos += 1
        return list_milestones(project_id)
    finally:
        conn.close()


def delete_milestone(project_id: str, milestone_id: str) -> bool:
    if not _is_safe_project_id(project_id) or not isinstance(milestone_id, str):
        raise ValueError("invalid id")
    conn = _connect()
    try:
        with conn:
            # Detach issues from the milestone rather than deleting them — an
            # issue outlives its milestone.
            conn.execute(
                "UPDATE issues SET milestone_id=NULL, updated_at=? "
                "WHERE milestone_id=? AND project_id=?",
                (_now(), milestone_id, project_id),
            )
            cur = conn.execute(
                "DELETE FROM milestones WHERE id=? AND project_id=?",
                (milestone_id, project_id),
            )
        return bool(cur.rowcount)
    finally:
        conn.close()


# ── Issues ───────────────────────────────────────────────────────────────────

def list_issues(
    project_id: str, *, status: Optional[str] = None, milestone_id: Optional[str] = None
) -> list[dict[str, Any]]:
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    clauses = ["project_id=?"]
    params: list[Any] = [project_id]
    if status:
        clauses.append("status=?")
        params.append(_coerce_status(status, ISSUE_STATUSES, "open"))
    if milestone_id:
        clauses.append("milestone_id=?")
        params.append(milestone_id)
    where = " AND ".join(clauses)
    conn = _connect()
    try:
        rows = conn.execute(
            f"SELECT * FROM issues WHERE {where} ORDER BY position ASC, created_at ASC",
            tuple(params),
        ).fetchall()
        return [_row_to_issue(r) for r in rows]
    finally:
        conn.close()


def create_issue(
    project_id: str,
    *,
    title: Any,
    body: Any = "",
    status: Any = None,
    priority: Any = None,
    labels: Any = None,
    milestone_id: Any = None,
) -> dict[str, Any]:
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    clean_title = _clean_title(title)
    clean_status = _coerce_status(status, ISSUE_STATUSES, "open")
    clean_priority = _coerce_status(priority, ISSUE_PRIORITIES, "medium")
    clean_labels = _clean_labels(labels)
    mid = str(milestone_id).strip() if milestone_id else None
    import json as _json

    now = _now()
    iid = _new_id()
    conn = _connect()
    try:
        with conn:
            pos_row = conn.execute(
                "SELECT COALESCE(MAX(position), -1) + 1 AS next FROM issues "
                "WHERE project_id=?",
                (project_id,),
            ).fetchone()
            position = int(pos_row["next"]) if pos_row else 0
            conn.execute(
                "INSERT INTO issues "
                "(id, project_id, milestone_id, title, body, status, priority, "
                " labels, position, created_at, updated_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (
                    iid,
                    project_id,
                    mid,
                    clean_title,
                    _clean_body(body),
                    clean_status,
                    clean_priority,
                    _json.dumps(clean_labels),
                    position,
                    now,
                    now,
                ),
            )
        row = conn.execute("SELECT * FROM issues WHERE id=?", (iid,)).fetchone()
        return _row_to_issue(row)
    finally:
        conn.close()


def update_issue(
    project_id: str, issue_id: str, fields: dict[str, Any]
) -> Optional[dict[str, Any]]:
    if not _is_safe_project_id(project_id) or not isinstance(issue_id, str):
        raise ValueError("invalid id")
    conn = _connect()
    try:
        existing = conn.execute(
            "SELECT * FROM issues WHERE id=? AND project_id=?",
            (issue_id, project_id),
        ).fetchone()
        if not existing:
            return None
        import json as _json

        updates: dict[str, Any] = {}
        if "title" in fields:
            updates["title"] = _clean_title(fields["title"])
        if "body" in fields:
            updates["body"] = _clean_body(fields["body"])
        if "status" in fields:
            updates["status"] = _coerce_status(
                fields["status"], ISSUE_STATUSES, existing["status"]
            )
        if "priority" in fields:
            updates["priority"] = _coerce_status(
                fields["priority"], ISSUE_PRIORITIES, existing["priority"]
            )
        if "labels" in fields:
            updates["labels"] = _json.dumps(_clean_labels(fields["labels"]))
        if "milestone_id" in fields:
            mid = fields["milestone_id"]
            updates["milestone_id"] = str(mid).strip() if mid else None
        if "position" in fields:
            try:
                updates["position"] = int(fields["position"])
            except (TypeError, ValueError):
                raise ValueError("position must be an integer") from None
        updates["updated_at"] = _now()
        assignments = ", ".join(f"{k}=?" for k in updates)
        with conn:
            conn.execute(
                f"UPDATE issues SET {assignments} WHERE id=? AND project_id=?",
                (*updates.values(), issue_id, project_id),
            )
        row = conn.execute("SELECT * FROM issues WHERE id=?", (issue_id,)).fetchone()
        return _row_to_issue(row)
    finally:
        conn.close()


def delete_issue(project_id: str, issue_id: str) -> bool:
    if not _is_safe_project_id(project_id) or not isinstance(issue_id, str):
        raise ValueError("invalid id")
    conn = _connect()
    try:
        with conn:
            cur = conn.execute(
                "DELETE FROM issues WHERE id=? AND project_id=?",
                (issue_id, project_id),
            )
        return bool(cur.rowcount)
    finally:
        conn.close()


# ── Aggregate / maintenance ──────────────────────────────────────────────────

def project_summary(project_id: str) -> dict[str, Any]:
    """Counts for a project board header: milestones, issues by status."""
    if not _is_safe_project_id(project_id):
        raise ValueError("invalid project_id")
    conn = _connect()
    try:
        ms_count = conn.execute(
            "SELECT COUNT(*) AS c FROM milestones WHERE project_id=?", (project_id,)
        ).fetchone()["c"]
        by_status = {s: 0 for s in ISSUE_STATUSES}
        for row in conn.execute(
            "SELECT status, COUNT(*) AS c FROM issues WHERE project_id=? GROUP BY status",
            (project_id,),
        ).fetchall():
            by_status[row["status"]] = row["c"]
        total = sum(by_status.values())
        done = by_status.get("done", 0)
        return {
            "milestones": ms_count,
            "issues_total": total,
            "issues_by_status": by_status,
            "issues_done": done,
            "progress": (done / total) if total else 0.0,
        }
    finally:
        conn.close()


def delete_project_data(project_id: str) -> int:
    """Remove all milestones + issues for a project (project delete cascade).

    Returns the number of rows removed. Missing project_id (or an unsafe one) is
    a no-op returning 0 — the catalog delete path calls this best-effort.
    """
    if not _is_safe_project_id(project_id):
        return 0
    conn = _connect()
    try:
        with conn:
            c1 = conn.execute(
                "DELETE FROM milestones WHERE project_id=?", (project_id,)
            ).rowcount
            c2 = conn.execute(
                "DELETE FROM issues WHERE project_id=?", (project_id,)
            ).rowcount
        return int(c1) + int(c2)
    finally:
        conn.close()


def orphaned_project_ids(known_project_ids: Iterable[str]) -> list[str]:
    """Project ids present in webui.db but absent from the catalog.

    Used by a maintenance sweep to prune rows left behind when a project was
    deleted out-of-band. Read-only.
    """
    known = {p for p in known_project_ids if isinstance(p, str)}
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT DISTINCT project_id FROM ("
            "  SELECT project_id FROM milestones"
            "  UNION SELECT project_id FROM issues)"
        ).fetchall()
        return [r["project_id"] for r in rows if r["project_id"] not in known]
    finally:
        conn.close()
