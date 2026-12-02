"""Tests for the playbooks subsystem (api/playbooks.py).

Covers: discovery, manifest parsing, slug safety, and the instantiate copy —
including the path-traversal sandbox that must reject any escape from the
playbooks root or the target workspace.
"""

import pytest


@pytest.fixture()
def pbroots(tmp_path, monkeypatch):
    """A fake playbooks root + a patch of api.playbooks.playbooks_root()."""
    import api.playbooks as pb

    root = tmp_path / "playbooks"
    (root / "landing-page" / "templates").mkdir(parents=True)
    (root / "landing-page" / "PLAYBOOK.md").write_text(
        "---\ntitle: Landing Page\n---\n\n# Landing Page\n\nBuild a fast page.\n"
    )
    (root / "landing-page" / "templates" / "index.html").write_text("<html>hi</html>")
    (root / "slides").mkdir()
    (root / "slides" / "PLAYBOOK.md").write_text("# Slides\n\nDeck builder.\n")
    (root / "no-manifest").mkdir()  # skipped: no PLAYBOOK.md
    (root / "Bad_Slug").mkdir()  # skipped: unsafe slug
    (root / "Bad_Slug" / "PLAYBOOK.md").write_text("# x")

    monkeypatch.setattr(pb, "playbooks_root", lambda: root)
    return pb, root, tmp_path


# ── Discovery ────────────────────────────────────────────────────────────────

def test_list_playbooks_skips_invalid(pbroots):
    pb, _, _ = pbroots
    slugs = [p["slug"] for p in pb.list_playbooks()]
    assert slugs == ["landing-page", "slides"]  # sorted, invalid dirs dropped


def test_list_playbooks_reports_templates(pbroots):
    pb, _, _ = pbroots
    lp = next(p for p in pb.list_playbooks() if p["slug"] == "landing-page")
    assert lp["title"] == "Landing Page"
    assert lp["template_count"] == 1
    assert lp["description"] == "Build a fast page."


def test_read_playbook_body(pbroots):
    pb, _, _ = pbroots
    got = pb.read_playbook("landing-page")
    assert got["title"] == "Landing Page"
    assert "# Landing Page" in got["markdown"]
    assert got["templates"] == ["templates/index.html"]


def test_read_playbook_missing(pbroots):
    pb, _, _ = pbroots
    assert pb.read_playbook("nope") is None
    assert pb.read_playbook("../etc") is None


# ── Slug safety ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize(
    "slug,ok",
    [
        ("landing-page", True),
        ("a", True),
        ("a1-b2", True),
        ("../etc", False),
        ("a/b", False),
        ("", False),
        ("UPPER", False),
        (".hidden", False),
        ("a" * 100, False),
        (None, False),
    ],
)
def test_is_safe_slug(pbroots, slug, ok):
    pb, _, _ = pbroots
    assert pb.is_safe_slug(slug) is ok


# ── Instantiate ──────────────────────────────────────────────────────────────

def test_instantiate_copies_templates(pbroots):
    pb, _, tmp = pbroots
    target = tmp / "newproj"
    res = pb.instantiate_playbook("landing-page", target)
    assert "PLAYBOOK.md" in res["written"]
    assert "templates/index.html" in res["written"]
    assert (target / "PLAYBOOK.md").is_file()
    assert (target / "templates" / "index.html").read_text() == "<html>hi</html>"


def test_instantiate_does_not_clobber(pbroots):
    pb, _, tmp = pbroots
    target = tmp / "newproj"
    pb.instantiate_playbook("landing-page", target)
    (target / "PLAYBOOK.md").write_text("EDIT")
    res = pb.instantiate_playbook("landing-page", target)
    assert "PLAYBOOK.md" in res["skipped"]
    assert (target / "PLAYBOOK.md").read_text() == "EDIT"


def test_instantiate_overwrite(pbroots):
    pb, _, tmp = pbroots
    target = tmp / "newproj"
    pb.instantiate_playbook("landing-page", target)
    (target / "PLAYBOOK.md").write_text("EDIT")
    pb.instantiate_playbook("landing-page", target, overwrite=True)
    assert (target / "PLAYBOOK.md").read_text() != "EDIT"


@pytest.mark.parametrize("bad", ["../etc", "..", "a/../../b", ""])
def test_instantiate_rejects_traversal_slug(pbroots, bad):
    pb, _, tmp = pbroots
    with pytest.raises(ValueError):
        pb.instantiate_playbook(bad, tmp / "x")


def test_instantiate_rejects_missing_playbook(pbroots):
    pb, _, tmp = pbroots
    with pytest.raises(ValueError):
        pb.instantiate_playbook("does-not-exist", tmp / "x")


def test_instantiate_rejects_empty_target(pbroots):
    pb, _, _ = pbroots
    with pytest.raises(ValueError):
        pb.instantiate_playbook("landing-page", "")


def test_instantiate_rejects_file_target(pbroots):
    pb, _, tmp = pbroots
    f = tmp / "afile.txt"
    f.write_text("x")
    with pytest.raises(ValueError):
        pb.instantiate_playbook("landing-page", f)
