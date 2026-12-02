"""Playbooks: markdown starter guides + scaffoldable templates.

A *playbook* is a directory under ``playbooks/`` at the repo root containing:

    playbooks/<slug>/
        PLAYBOOK.md      # the guide the user reads and the agent follows
        templates/       # OPTIONAL starter files copied on launch

Everything is plain markdown + static files — no template engine, no new
dependency (the repo forbids adding deps/frameworks; see AGENTS.md). Discovery
mirrors the skill-dir contract the runner already exposes: a directory with a
``PLAYBOOK.md`` manifest plus an optional ``templates/`` payload.

Launching a playbook *instantiates* it: the ``templates/`` tree is copied
(materialised) into a target workspace. That is why instantiation is the only
operation touching the filesystem outside the playbooks dir, and why it is
sandboxed twice — the source is proven to be inside the playbooks root, and the
destination is proven to be inside the caller-supplied workspace.

Slug safety: a slug is a single path segment (``[a-z0-9][a-z0-9-]*``). Anything
with ``/``, ``..``, or a leading dot is rejected before it reaches the
filesystem, so a crafted slug can never escape the playbooks root.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Repo root = parent of the ``api`` package directory.
_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEFAULT_PLAYBOOKS_ROOT = _REPO_ROOT / "playbooks"

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")

# Cap the manifest read so a runaway generator script can't OOM discovery.
_MAX_PLAYBOOK_BYTES = 512 * 1024
_MAX_TEMPLATE_FILES = 512


def playbooks_root() -> Path:
    """Resolve the playbooks root at call time (tests monkeypatch this)."""
    try:
        from api import config as _config  # type: ignore

        override = getattr(_config, "PLAYBOOKS_ROOT", None)
        if override:
            return Path(override)
    except Exception:
        pass
    return _DEFAULT_PLAYBOOKS_ROOT


def is_safe_slug(slug: Any) -> bool:
    """True iff ``slug`` is a single safe path segment.

    Rejects empty, non-str, uppercase, dots, slashes, and over-length values —
    everything that could traverse out of the playbooks root or collide with a
    hidden file.
    """
    if not isinstance(slug, str):
        return False
    return bool(_SLUG_RE.match(slug))


def _read_frontmatter_title(text: str) -> Optional[str]:
    """Pull a ``title:`` out of a leading YAML-ish frontmatter block.

    Deliberately tiny: playbooks are content, and we already depend on PyYAML,
    but a full parse for one key is overkill and a malformed block should not
    hide the playbook. Handles ``---`` fenced blocks only.
    """
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    block = text[3:end]
    for line in block.splitlines():
        line = line.strip()
        if line.lower().startswith("title:"):
            value = line.split(":", 1)[1].strip().strip('"').strip("'")
            return value or None
    return None


def _first_heading(text: str) -> Optional[str]:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip() or None
    return None


def _parse_description(text: str) -> str:
    """First non-empty, non-heading, non-frontmatter prose line, trimmed."""
    lines = text.splitlines()
    idx = 0
    # Skip a leading ``---`` fenced frontmatter block entirely.
    if lines and lines[0].strip() == "---":
        idx = 1
        while idx < len(lines) and lines[idx].strip() != "---":
            idx += 1
        idx += 1  # move past the closing fence
    for line in lines[idx:]:
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("---"):
            continue
        # strip a leading list marker / blockquote for readability
        s = re.sub(r"^[-*>\s]+", "", s).strip()
        if s:
            return s[:240]
    return ""


def _read_text(path: Path) -> str:
    try:
        data = path.read_bytes()
    except OSError:
        return ""
    if len(data) > _MAX_PLAYBOOK_BYTES:
        data = data[:_MAX_PLAYBOOK_BYTES]
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace")


def _templates_for(slug_dir: Path) -> list[str]:
    """Relative POSIX paths of every file under ``templates/`` (sorted, capped)."""
    tdir = slug_dir / "templates"
    if not tdir.is_dir():
        return []
    out: list[str] = []
    for p in sorted(tdir.rglob("*")):
        if p.is_file():
            out.append(p.relative_to(slug_dir).as_posix())
            if len(out) >= _MAX_TEMPLATE_FILES:
                break
    return out


def list_playbooks() -> list[dict[str, Any]]:
    """Discover every valid playbook. A dir without PLAYBOOK.md is skipped."""
    root = playbooks_root()
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for entry in sorted(root.iterdir(), key=lambda p: p.name):
        if not entry.is_dir() or not is_safe_slug(entry.name):
            continue
        manifest = entry / "PLAYBOOK.md"
        if not manifest.is_file():
            continue
        text = _read_text(manifest)
        title = _read_frontmatter_title(text) or _first_heading(text) or entry.name
        templates = _templates_for(entry)
        out.append(
            {
                "slug": entry.name,
                "title": title,
                "description": _parse_description(text),
                "template_count": len([t for t in templates if not t.endswith("/")]),
                "templates": templates,
            }
        )
    return out


def read_playbook(slug: str) -> Optional[dict[str, Any]]:
    """Return the full manifest + markdown body for ``slug`` (or None)."""
    if not is_safe_slug(slug):
        return None
    slug_dir = playbooks_root() / slug
    manifest = slug_dir / "PLAYBOOK.md"
    if not manifest.is_file():
        return None
    text = _read_text(manifest)
    return {
        "slug": slug,
        "title": _read_frontmatter_title(text) or _first_heading(text) or slug,
        "description": _parse_description(text),
        "markdown": text,
        "templates": _templates_for(slug_dir),
    }


def _safe_destination(base: Path, rel: str) -> Optional[Path]:
    """Resolve ``rel`` under ``base``, rejecting anything that escapes it."""
    # Reject absolute paths and any '..' segment up front (belt).
    rel_path = Path(rel)
    if rel_path.is_absolute():
        return None
    base_resolved = base.resolve()
    candidate = (base_resolved / rel_path).resolve()
    try:
        candidate.relative_to(base_resolved)  # braces (suspenders)
    except ValueError:
        return None
    return candidate


def instantiate_playbook(
    slug: str,
    target_dir: str | Path,
    *,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Materialise a playbook's ``templates/`` into ``target_dir``.

    Returns ``{"slug", "target", "written": [...], "skipped": [...],
    "playbook_file": <abs path or None>}``.

    ``PLAYBOOK.md`` itself is copied too (as ``PLAYBOOK.md``) so the guide
    travels with the scaffold. Existing files are skipped unless
    ``overwrite=True`` — never silently clobber a user's work.

    Raises ValueError on an unsafe slug or an unusable target path.
    """
    if not is_safe_slug(slug):
        raise ValueError("invalid playbook slug")
    slug_dir = (playbooks_root() / slug)
    manifest = slug_dir / "PLAYBOOK.md"
    if not manifest.is_file():
        raise ValueError("playbook not found")

    target = Path(target_dir)
    if not target_dir or str(target_dir).strip() == "":
        raise ValueError("target workspace required")
    target = target.expanduser()
    if target.exists() and not target.is_dir():
        raise ValueError("target is not a directory")

    source_root = slug_dir.resolve()
    target.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    skipped: list[str] = []

    # Copy the guide itself, then every template file.
    jobs: list[tuple[Path, str]] = [(manifest, "PLAYBOOK.md")]
    tdir = slug_dir / "templates"
    if tdir.is_dir():
        for p in sorted(tdir.rglob("*")):
            if p.is_file():
                jobs.append((p, p.relative_to(slug_dir).as_posix()))

    for src, rel in jobs:
        # Prove the SOURCE is inside this playbook (symlink escape guard).
        try:
            src.resolve().relative_to(source_root)
        except ValueError:
            skipped.append(rel)
            continue
        dest = _safe_destination(target, rel)
        if dest is None:
            skipped.append(rel)
            continue
        if dest.exists() and not overwrite:
            skipped.append(rel)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        written.append(rel)

    playbook_dest = target / "PLAYBOOK.md"
    return {
        "slug": slug,
        "target": str(target.resolve()),
        "written": written,
        "skipped": skipped,
        "playbook_file": str(playbook_dest) if playbook_dest.exists() else None,
    }


def load_playbook_json(path: Path) -> dict[str, Any]:
    """Tiny helper for tests/fixtures that ship a playbook spec as JSON."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


# ── Write operations (authoring) ──────────────────────────────────────────────
# Markdown-only authoring: a playbook is created/updated by writing its
# ``PLAYBOOK.md``. Templates stay a filesystem concern and are out of scope for
# the UI (deferred) — so these functions never touch a ``templates/`` tree.

# Cap what we will write so a run-away client cannot fill the disk.
_MAX_MARKDOWN_BYTES = 512 * 1024


def create_playbook(slug: str, markdown: str) -> dict[str, Any]:
    """Create a new ``playbooks/<slug>/PLAYBOOK.md``.

    Raises ValueError on an unsafe slug, a missing body, or a slug that already
    exists (no silent clobber — the caller must use ``update_playbook``).
    """
    if not is_safe_slug(slug):
        raise ValueError("invalid playbook slug")
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("markdown body required")
    text = markdown[:_MAX_MARKDOWN_BYTES]
    slug_dir = playbooks_root() / slug
    if slug_dir.exists():
        raise ValueError("playbook already exists")
    slug_dir.mkdir(parents=True, exist_ok=False)
    (slug_dir / "PLAYBOOK.md").write_text(text, encoding="utf-8")
    return read_playbook(slug)


def update_playbook(slug: str, markdown: str) -> dict[str, Any]:
    """Overwrite ``playbooks/<slug>/PLAYBOOK.md``. Raises ValueError if missing."""
    if not is_safe_slug(slug):
        raise ValueError("invalid playbook slug")
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("markdown body required")
    manifest = playbooks_root() / slug / "PLAYBOOK.md"
    if not manifest.is_file():
        raise ValueError("playbook not found")
    manifest.write_text(markdown[:_MAX_MARKDOWN_BYTES], encoding="utf-8")
    return read_playbook(slug)


def delete_playbook(slug: str) -> bool:
    """Remove ``playbooks/<slug>/`` (manifest + templates). False if absent.

    Fails closed: only ever removes a single directory directly under the
    resolved playbooks root (defence in depth on top of ``is_safe_slug``).
    """
    if not is_safe_slug(slug):
        raise ValueError("invalid playbook slug")
    root = playbooks_root().resolve()
    slug_dir = (root / slug).resolve()
    try:
        slug_dir.relative_to(root)
    except ValueError:
        raise ValueError("invalid playbook slug") from None
    if slug_dir == root or not slug_dir.is_dir():
        return False
    shutil.rmtree(slug_dir)
    return True
