from __future__ import annotations

import json

import pytest

from auto_refactor import workspace
from auto_refactor.proc import git
from auto_refactor.workspace import WorkspaceError

from .conftest import PACKAGE, write


def test_clone_is_complete_and_cannot_push(ws, origin):
    assert (ws.root / PACKAGE / "shapes/core.py").is_file()
    assert ws.repos() == [".", "libs"]
    for repo in ws.repos():
        directory = ws.repo_dir(repo)
        assert git(directory, "branch", "--show-current").strip() == "auto-refactor/t1"
        assert git(directory, "remote", "get-url", "--push", "origin").strip() == "DISABLED"
        assert ws.commits[repo] == ws.rev(repo)
    assert workspace.open_workspace(ws.home) == ws
    with pytest.raises(WorkspaceError, match="すでに"):
        workspace.create(origin, "t1", base=ws.home.parent, install=False)


def test_failed_creation_leaves_nothing(tmp_path, origin, monkeypatch):
    def fail(root):
        raise RuntimeError("no network")

    monkeypatch.setattr(workspace, "_install", fail)
    with pytest.raises(RuntimeError, match="no network"):
        workspace.create(origin, "x", base=tmp_path)
    assert not (tmp_path / "x").exists()


@pytest.mark.parametrize("name", ["", "..", "../x", "a/b", ".hidden", "-x"])
def test_bad_ids(name, tmp_path):
    with pytest.raises(WorkspaceError):
        workspace.resolve_home(name, tmp_path)


def test_destructive_operations_need_the_marker(tmp_path, ws):
    precious = tmp_path / "precious"
    write(precious, {"repo/.git/HEAD": "x", "file": "keep"})
    for action in (workspace.remove, workspace.open_workspace):
        with pytest.raises(WorkspaceError, match="目印"):
            action(precious)
    # 別の場所へ写した目印では動かない。
    (precious / "workspace.json").write_text((ws.home / "workspace.json").read_text())
    with pytest.raises(WorkspaceError, match="場所が違います"):
        workspace.remove(precious)
    assert (precious / "file").read_text() == "keep"
    workspace.remove(ws.home)
    assert not ws.home.exists()


def test_reset_restores_every_repository(ws, edit):
    edit("shapes/core.py", "value > 3", "value > 4")
    write(ws.root, {"libs/new.txt": "x", "junk.txt": "x"})
    assert sorted(ws.dirty("libs")) == ["libs/new.txt", f"{PACKAGE}/shapes/core.py"]
    assert ws.dirty(".") == ["junk.txt"]
    ws.reset()
    assert ws.dirty("libs") == ws.dirty(".") == []
    assert ws.python.is_file()  # gitignore されたものは残す


def test_at_tree_swaps_and_restores(ws, edit):
    path = ws.root / PACKAGE / "shapes/core.py"
    edit("shapes/core.py", "value > 3", "value > 4")
    write(ws.root, {f"{PACKAGE}/shapes/added.py": "A = 1\n"})
    (ws.root / PACKAGE / "shapes/report.py").unlink()
    before = ws.tree_key()
    with pytest.raises(ValueError, match="inside"):
        with ws.at_tree("libs", "HEAD"):
            assert "value > 3" in path.read_text()
            assert (ws.root / PACKAGE / "shapes/report.py").is_file()
            assert not (ws.root / PACKAGE / "shapes/added.py").exists()
            raise ValueError("inside")
    assert ws.tree_key() == before
    assert "value > 4" in path.read_text()
    assert not (ws.root / PACKAGE / "shapes/report.py").exists()


def test_recover_after_a_kill(ws, edit):
    edit("shapes/core.py", "value > 3", "value > 4")
    tree = ws.stage("libs")
    (ws.home / "restore.json").write_text(json.dumps({"repo": "libs", "tree": tree}))
    git(ws.repo_dir("libs"), "read-tree", "-u", "--reset", "HEAD")
    workspace.open_workspace(ws.home)
    assert "value > 4" in (ws.root / PACKAGE / "shapes/core.py").read_text()
    assert not (ws.home / "restore.json").exists()


def test_origin_fingerprint_and_not_included(origin):
    clean = workspace.fingerprint(origin)
    assert workspace.not_included(origin) == []
    extra = origin / "libs" / "note.txt"
    try:
        extra.write_text("a")
        first = workspace.fingerprint(origin)
        extra.write_text("b")
        assert clean != first != workspace.fingerprint(origin)
        assert workspace.not_included(origin) == ["libs: 未コミットの変更 1 件"]
    finally:
        extra.unlink()
    assert workspace.fingerprint(origin) == clean


def test_uv_run_does_not_touch_the_shared_venv(ws):
    """写しの中の ``uv run`` が、共有する venv をその写しに向け直さないようにする。"""
    assert ws.env()["UV_NO_SYNC"] == "1"
