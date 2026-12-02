"""Regression: the playbook slug guard is load-bearing (traversal sandbox).

Fail-before / pass-after evidence for the instantiate sandbox.

Without ``is_safe_slug`` rejecting ``..``, a slug like ``../sibling`` resolves
to a playbook directory *outside* the playbooks root and instantiate copies
files out of the sandbox. This test pins the guard so that regression can never
land silently.

Recorded evidence (maintainer run):
  $ python - <<'PY'
  ... pb.is_safe_slug = lambda s: True          # simulate the regression
  ... pb.instantiate_playbook("../sibling", out)
  ... -> wrote ['PLAYBOOK.md']  (escape reachable — the bug)
  # with the real guard:
  ... -> ValueError: invalid playbook slug      (contained)
  PY
"""

import pytest


@pytest.fixture()
def layout(tmp_path, monkeypatch):
    """A playbooks root and a sibling dir (outside it) that both look valid."""
    import api.playbooks as pb

    root = tmp_path / "playbooks"
    (root / "landing-page" / "templates").mkdir(parents=True)
    (root / "landing-page" / "PLAYBOOK.md").write_text("# Landing Page\n")
    (root / "landing-page" / "templates" / "index.html").write_text("<html>hi</html>")

    sibling = tmp_path / "sibling"
    sibling.mkdir()
    (sibling / "PLAYBOOK.md").write_text("# Secret — outside the sandbox\n")

    monkeypatch.setattr(pb, "playbooks_root", lambda: root)
    return pb, tmp_path


def test_guard_rejects_dotdot_segments(layout):
    pb, _ = layout
    assert pb.is_safe_slug("..") is False
    assert pb.is_safe_slug("../sibling") is False
    assert pb.is_safe_slug("a/../../b") is False


def test_traversal_slug_is_contained(layout):
    """The real guard stops the escape that the weak guard allowed."""
    pb, tmp_path = layout
    out = tmp_path / "out"
    with pytest.raises(ValueError):
        pb.instantiate_playbook("../sibling", out)
    # Nothing was written outside (or inside) the intended target.
    assert not (out / "PLAYBOOK.md").exists()


def test_guard_is_load_bearing(layout):
    """Prove the escape is reachable if the guard is removed.

    This documents the exact failure mode the guard prevents: substituting a
    permissive ``is_safe_slug`` lets ``../sibling`` copy its manifest out.
    """
    pb, tmp_path = layout
    out = tmp_path / "out"
    original = pb.is_safe_slug
    try:
        pb.is_safe_slug = lambda s: bool(s)  # permissive (the regression)
        res = pb.instantiate_playbook("../sibling", out)
        assert "PLAYBOOK.md" in res["written"], "escape should be reachable without the guard"
    finally:
        pb.is_safe_slug = original
