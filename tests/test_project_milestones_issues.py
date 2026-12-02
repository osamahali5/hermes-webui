"""Tests for the project milestone + issue store (api/projects.py).

Covers the dedicated webui.db store: schema bootstrap, CRUD, ordering, the
milestone-delete detach behaviour, validation, and the project-delete cascade.

State isolation: each test points HERMES_WEBUI_STATE_DIR-style resolution at a
tmp dir by monkeypatching ``api.config.STATE_DIR`` and resetting the module's
bootstrap flag, so runs never touch a real webui.db.
"""

import pytest


@pytest.fixture()
def store(tmp_path, monkeypatch):
    """Fresh, isolated api.projects bound to a temp STATE_DIR."""
    import api.config as cfg
    import api.projects as proj

    monkeypatch.setattr(cfg, "STATE_DIR", tmp_path, raising=False)
    monkeypatch.setattr(proj, "_bootstrapped", False, raising=False)
    proj._db_path = lambda: tmp_path / "webui.db"
    yield proj


PID = "abc123def456"


# ── Schema bootstrap ─────────────────────────────────────────────────────────

def test_schema_bootstrap_is_idempotent(store, tmp_path):
    store.create_milestone(PID, title="A")
    # Re-run bootstrap from a clean flag: must not raise, must not lose rows.
    store._bootstrapped = False
    conn = store._connect()
    try:
        n = conn.execute("SELECT COUNT(*) FROM milestones").fetchone()[0]
    finally:
        conn.close()
    assert n == 1

    tables = _table_names(tmp_path / "webui.db")
    assert {"milestones", "issues"} <= tables


def _table_names(db_path):
    import sqlite3

    conn = sqlite3.connect(str(db_path))
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    finally:
        conn.close()
    return {r[0] for r in rows}


# ── Milestones ───────────────────────────────────────────────────────────────

def test_milestone_create_and_order(store):
    m1 = store.create_milestone(PID, title="First")
    m2 = store.create_milestone(PID, title="Second")
    m3 = store.create_milestone(PID, title="Third")
    assert [m["position"] for m in store.list_milestones(PID)] == [0, 1, 2]

    store.reorder_milestones(PID, [m3["id"], m1["id"], m2["id"]])
    titles = [m["title"] for m in store.list_milestones(PID)]
    assert titles == ["Third", "First", "Second"]


def test_milestone_requires_title(store):
    with pytest.raises(ValueError):
        store.create_milestone(PID, title="   ")


def test_milestone_update_fields(store):
    m = store.create_milestone(PID, title="M", description="d")
    updated = store.update_milestone(
        PID, m["id"], {"title": "M2", "status": "closed", "due_date": "2026-02-01"}
    )
    assert updated["title"] == "M2"
    assert updated["status"] == "closed"
    assert updated["due_date"] == "2026-02-01"


def test_milestone_delete_detaches_issues(store):
    m = store.create_milestone(PID, title="M")
    iss = store.create_issue(PID, title="I", milestone_id=m["id"])
    assert iss["milestone_id"] == m["id"]

    assert store.delete_milestone(PID, m["id"]) is True
    after = store.update_issue(PID, iss["id"], {})
    assert after["milestone_id"] is None, "issue must survive its milestone"


# ── Issues ───────────────────────────────────────────────────────────────────

def test_issue_labels_parse_and_dedupe(store):
    i = store.create_issue(PID, title="I", labels="a, b,a , c")
    assert i["labels"] == ["a", "b", "c"]


def test_issue_status_and_priority_validation(store):
    with pytest.raises(ValueError):
        store.create_issue(PID, title="I", status="nope")
    with pytest.raises(ValueError):
        store.create_issue(PID, title="I", priority="nope")
    i = store.create_issue(PID, title="I", status="in_progress", priority="urgent")
    assert i["status"] == "in_progress" and i["priority"] == "urgent"


def test_issue_move_and_summary(store):
    store.create_issue(PID, title="A")
    b = store.create_issue(PID, title="B")
    store.update_issue(PID, b["id"], {"status": "done"})
    s = store.project_summary(PID)
    assert s["issues_by_status"]["open"] == 1
    assert s["issues_by_status"]["done"] == 1
    assert s["progress"] == 0.5


def test_issue_filter_by_status_and_milestone(store):
    m = store.create_milestone(PID, title="M")
    store.create_issue(PID, title="A", milestone_id=m["id"])
    store.create_issue(PID, title="B", status="done")
    assert len(store.list_issues(PID, milestone_id=m["id"])) == 1
    assert len(store.list_issues(PID, status="done")) == 1


def test_delete_issue(store):
    i = store.create_issue(PID, title="I")
    assert store.delete_issue(PID, i["id"]) is True
    assert store.delete_issue(PID, i["id"]) is False


# ── Validation / safety ──────────────────────────────────────────────────────

@pytest.mark.parametrize("bad", ["", "../etc", "a/b", "x" * 200, None, 5])
def test_unsafe_project_id_rejected(store, bad):
    with pytest.raises(ValueError):
        store.list_issues(bad)


def test_delete_project_data_cascade(store):
    m = store.create_milestone(PID, title="M")
    store.create_issue(PID, title="A", milestone_id=m["id"])
    store.create_issue(PID, title="B")
    removed = store.delete_project_data(PID)
    assert removed == 3  # 1 milestone + 2 issues
    assert store.project_summary(PID)["issues_total"] == 0


def test_delete_project_data_unsafe_id_is_noop(store):
    assert store.delete_project_data("../etc") == 0


def test_orphaned_project_ids(store):
    store.create_issue("known001", title="A")
    store.create_issue("gone0000001", title="B")
    orphans = store.orphaned_project_ids(["known001"])
    assert orphans == ["gone0000001"]
