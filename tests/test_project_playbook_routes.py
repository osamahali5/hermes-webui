"""Route-level tests for the milestone/issue/playbook endpoints.

Rather than spin the full HTTP server (which drags in auth + agent deps), these
call ``handle_get`` / ``handle_post`` directly with a minimal fake handler —
the same layer the repo's other route tests exercise — to prove the new paths
are wired into the dispatcher and parse their inputs.

The dispatcher returns True when a path is handled; a False for a new path
means the branch is missing (the failure this guards against).
"""

import io
import json
from urllib.parse import urlparse

import pytest


class _FakeHandler:
    """Minimal BaseHTTPRequestHandler stand-in capturing the JSON response.

    ``read_body`` (api.helpers) reads ``handler.headers['Content-Length']`` and
    ``handler.rfile`` — so we provide both, mirroring a real request.
    """

    def __init__(self, body_bytes: bytes = b""):
        self.status = None
        self.payload = None
        self.headers = {"Content-Length": str(len(body_bytes))}
        self.rfile = io.BytesIO(body_bytes)
        self.close_connection = False

    def send_response(self, code, *a, **k):
        self.status = code

    def send_header(self, *a, **k):
        pass

    def end_headers(self):
        pass

    def _write(self, data):
        try:
            self.payload = json.loads(data)
        except Exception:
            self.payload = data

    @property
    def wfile(self):
        outer = self

        class _W:
            def write(self, data, *a):
                outer._write(data)

        return _W()


@pytest.fixture()
def routes(tmp_path, monkeypatch):
    """Import api.routes with isolated state + a permissive ownership gate."""
    import api.config as cfg
    import api.models as models
    import api.projects as proj
    import api.routes as r

    projects_file = tmp_path / "projects.json"
    projects_file.write_text("[]")
    monkeypatch.setattr(cfg, "PROJECTS_FILE", projects_file, raising=False)
    monkeypatch.setattr(models, "PROJECTS_FILE", projects_file, raising=False)
    monkeypatch.setattr(models, "_projects_migrated", True, raising=False)
    monkeypatch.setattr(proj, "_bootstrapped", False, raising=False)
    monkeypatch.setattr(proj, "_db_path", lambda: tmp_path / "webui.db", raising=False)

    # Ownership gate is orthogonal here (covered by profile-scoping tests);
    # treat every id as owned so we exercise the delivery routes themselves.
    monkeypatch.setattr(r, "_project_owned_by_active_profile", lambda pid: True, raising=False)
    return r


def _post(routes, path, body):
    h = _FakeHandler(json.dumps(body).encode())
    parsed = urlparse(path)
    handled = routes.handle_post(h, parsed)
    return handled, h


def _get(routes, path):
    h = _FakeHandler()
    parsed = urlparse(path)
    handled = routes.handle_get(h, parsed)
    return handled, h


def test_post_milestone_create_is_wired(routes, monkeypatch):
    monkeypatch.setattr(
        routes, "load_projects",
        lambda *a, **k: [{"project_id": "proj00000001", "name": "P", "profile": "default"}],
        raising=False,
    )
    handled, h = _post(routes, "/api/projects/milestone/create",
                       {"project_id": "proj00000001", "title": "Ship v1"})
    assert handled is not False
    assert h.payload and h.payload.get("ok") is True
    assert h.payload["milestone"]["title"] == "Ship v1"


def test_post_issue_create_and_board(routes, monkeypatch):
    monkeypatch.setattr(
        routes, "load_projects",
        lambda *a, **k: [{"project_id": "proj00000001", "name": "P", "profile": "default"}],
        raising=False,
    )
    _post(routes, "/api/projects/issue/create",
          {"project_id": "proj00000001", "title": "Fix bug", "labels": ["p1"]})
    handled, h = _get(routes, "/api/projects/board?project_id=proj00000001")
    assert handled is not False
    assert h.payload["project_id"] == "proj00000001"
    assert "Fix bug" in [i["title"] for i in h.payload["issues"]]


def test_post_milestone_requires_title(routes):
    handled, h = _post(routes, "/api/projects/milestone/create",
                       {"project_id": "proj00000001"})
    assert handled is not False
    assert h.payload.get("error")


def test_post_issue_bad_status_rejected(routes):
    handled, h = _post(routes, "/api/projects/issue/create",
                       {"project_id": "proj00000001", "title": "x", "status": "bogus"})
    assert handled is not False
    assert h.payload.get("error")


def test_get_board_requires_project_id(routes):
    handled, h = _get(routes, "/api/projects/board")
    assert handled is not False
    assert h.payload.get("error")


def test_get_playbooks_is_wired(routes):
    handled, h = _get(routes, "/api/playbooks")
    assert handled is not False
    assert "playbooks" in h.payload


def test_post_playbook_instantiate_rejects_bad_slug(routes):
    handled, h = _post(routes, "/api/playbooks/instantiate", {"slug": "../etc"})
    assert handled is not False
    assert h.payload.get("error")


def test_post_playbook_create_update_delete_is_wired(routes, monkeypatch, tmp_path):
    import api.playbooks as pb

    root = tmp_path / "playbooks"
    root.mkdir()
    monkeypatch.setattr(pb, "playbooks_root", lambda: root)

    # create
    handled, h = _post(routes, "/api/playbooks/create",
                       {"slug": "my-guide", "markdown": "# My Guide\n\nBody.\n"})
    assert handled is not False
    assert h.payload.get("ok") is True
    assert (root / "my-guide" / "PLAYBOOK.md").is_file()

    # create again → refuses (no clobber)
    _, h2 = _post(routes, "/api/playbooks/create",
                  {"slug": "my-guide", "markdown": "# clobber"})
    assert h2.payload.get("error")

    # update
    handled, h3 = _post(routes, "/api/playbooks/update",
                        {"slug": "my-guide", "markdown": "# Renamed\n"})
    assert handled is not False
    assert h3.payload.get("ok") is True
    assert (root / "my-guide" / "PLAYBOOK.md").read_text() == "# Renamed\n"

    # delete
    handled, h4 = _post(routes, "/api/playbooks/delete", {"slug": "my-guide"})
    assert handled is not False
    assert h4.payload.get("ok") is True
    assert not (root / "my-guide").exists()


def test_post_playbook_create_rejects_bad_slug(routes):
    handled, h = _post(routes, "/api/playbooks/create",
                       {"slug": "../etc", "markdown": "# x"})
    assert handled is not False
    assert h.payload.get("error")


def test_post_playbook_delete_missing_is_404(routes, monkeypatch, tmp_path):
    import api.playbooks as pb

    root = tmp_path / "playbooks"
    root.mkdir()
    monkeypatch.setattr(pb, "playbooks_root", lambda: root)
    handled, h = _post(routes, "/api/playbooks/delete", {"slug": "nope"})
    assert handled is not False
    assert h.status == 404
    assert h.payload.get("error")
