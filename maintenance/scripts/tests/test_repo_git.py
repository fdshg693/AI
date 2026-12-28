from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import repo_git  # noqa: E402


def git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "protocol.file.allow=always", *args],
        cwd=cwd,
        check=True,
        capture_output=True,
    )


def init_repo(path: Path) -> None:
    path.mkdir(parents=True)
    git(path, "init", "-q")
    git(path, "config", "user.email", "test@example.com")
    git(path, "config", "user.name", "test")
    git(path, "config", "commit.gpgsign", "false")
    git(path, "config", "core.hooksPath", "/dev/null")


def test_staged_files_show_and_add_reach_into_submodules(tmp_path: Path) -> None:
    upstream = tmp_path / "upstream"
    init_repo(upstream)
    (upstream / "a.txt").write_text("v1\n", encoding="utf-8")
    git(upstream, "add", "a.txt")
    git(upstream, "commit", "-q", "-m", "init")

    root = tmp_path / "umbrella"
    init_repo(root)
    (root / "top.txt").write_text("top\n", encoding="utf-8")
    git(root, "add", "top.txt")
    git(root, "submodule", "add", "-q", str(upstream), "sub")
    git(root, "commit", "-q", "-m", "init")

    sub = root / "sub"
    git(sub, "config", "user.email", "test@example.com")
    git(sub, "config", "user.name", "test")
    (sub / "a.txt").write_text("v2\n", encoding="utf-8")
    (sub / "b.txt").write_text("new\n", encoding="utf-8")
    git(sub, "add", "a.txt")
    (root / "top.txt").write_text("top2\n", encoding="utf-8")
    git(root, "add", "top.txt")

    assert repo_git.submodule_paths(root) == ["sub"]
    assert repo_git.owner(root, "sub/a.txt") == (sub, "a.txt")
    assert repo_git.owner(root, "subx/a.txt") == (root, "subx/a.txt")
    assert sorted(repo_git.staged_files(root)) == ["sub/a.txt", "top.txt"]
    assert repo_git.show(root, "HEAD", "sub/a.txt") == "v1\n"
    assert repo_git.show(root, "HEAD", "top.txt") == "top\n"
    assert repo_git.show(root, "HEAD", "sub/missing.txt") is None

    assert repo_git.add(root, "sub/b.txt").returncode == 0
    assert sorted(repo_git.staged_files(root)) == ["sub/a.txt", "sub/b.txt", "top.txt"]


def test_uninitialized_submodule_is_skipped(tmp_path: Path) -> None:
    root = tmp_path / "umbrella"
    init_repo(root)
    (root / ".gitmodules").write_text(
        '[submodule "sub"]\n\tpath = sub\n\turl = https://example.invalid/sub.git\n',
        encoding="utf-8",
    )
    (root / "sub").mkdir()
    assert repo_git.submodule_paths(root) == []
    assert repo_git.staged_files(root) == []
    assert repo_git.missing_submodules(root) == {"sub"}


def test_under_any_matches_whole_path_segments() -> None:
    assert repo_git.under_any("sub", {"sub", "other"})
    assert repo_git.under_any("sub/a.txt", {"sub", "other"})
    assert not repo_git.under_any("subx/a.txt", {"sub", "other"})
    assert not repo_git.under_any("sub/a.txt", set())


def _umbrella_with_staged_sub(tmp_path: Path) -> tuple[Path, Path]:
    upstream = tmp_path / "upstream"
    init_repo(upstream)
    (upstream / "a.txt").write_text("v1\n", encoding="utf-8")
    git(upstream, "add", "a.txt")
    git(upstream, "commit", "-q", "-m", "init")

    root = tmp_path / "umbrella"
    init_repo(root)
    (root / "top.txt").write_text("top\n", encoding="utf-8")
    git(root, "add", "top.txt")
    git(root, "submodule", "add", "-q", str(upstream), "sub")
    git(root, "commit", "-q", "-m", "init")

    sub = root / "sub"
    (sub / "a.txt").write_text("v2\n", encoding="utf-8")
    git(sub, "add", "a.txt")
    (root / "top.txt").write_text("top2\n", encoding="utf-8")
    git(root, "add", "top.txt")
    return root, sub


def test_umbrella_hook_index_is_not_passed_to_submodules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # An umbrella pre-commit exports GIT_INDEX_FILE=.git/index (relative); in a
    # submodule .git is a file, so inheriting it made `git diff --cached` fail.
    root, _ = _umbrella_with_staged_sub(tmp_path)
    monkeypatch.setenv("GIT_INDEX_FILE", ".git/index")
    assert sorted(repo_git.staged_files(root)) == ["sub/a.txt", "top.txt"]


def test_submodule_hook_index_is_not_passed_to_umbrella(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    index = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-path", "index"],
        cwd=sub,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    monkeypatch.setenv("GIT_INDEX_FILE", index)
    assert sorted(repo_git.staged_files(root)) == ["sub/a.txt", "top.txt"]


def test_tracked_files_lists_umbrella_and_submodule_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    (sub / "new.txt").write_text("new\n", encoding="utf-8")
    git(sub, "add", "new.txt")
    (root / "untracked.txt").write_text("x\n", encoding="utf-8")
    expected = [".gitmodules", "sub", "top.txt", "sub/a.txt", "sub/new.txt"]
    assert repo_git.tracked_files(root) == expected

    # Called from the submodule's pre-commit: the umbrella must still list its own index.
    index = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-path", "index"],
        cwd=sub,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    monkeypatch.setenv("GIT_INDEX_FILE", index)
    assert repo_git.tracked_files(root) == expected


def test_ignored_files_checks_each_owner_even_when_tracked(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    (root / ".gitignore").write_text("local.json\n", encoding="utf-8")
    (sub / ".gitignore").write_text("a.txt\nsecret.toml\n", encoding="utf-8")

    paths = ["local.json", "top.txt", "sub/a.txt", "sub/secret.toml", "sub/local.json"]
    # sub/a.txt is tracked but matches a pattern; sub/local.json is not ignored
    # by the submodule (the umbrella's .gitignore does not apply inside it).
    assert repo_git.ignored_files(root, paths) == {"local.json", "sub/a.txt", "sub/secret.toml"}
    assert repo_git.ignored_files(root, []) == set()


def test_resolve_origin_and_staged_in_origin(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    (sub / "deep").mkdir()
    assert repo_git.resolve_origin(root, root) == "."
    assert repo_git.resolve_origin(root, sub / "deep") == "sub"
    assert repo_git.staged_in_origin(root, ".") == ["top.txt"]
    assert repo_git.staged_in_origin(root, "sub") == ["sub/a.txt"]
    assert repo_git.in_origin(root, "sub", "sub/a.txt")
    assert not repo_git.in_origin(root, ".", "sub/a.txt")

    other = tmp_path / "other"
    init_repo(other)
    with pytest.raises(RuntimeError, match="neither the umbrella"):
        repo_git.resolve_origin(root, other)


def test_scoped_staged_files_follows_the_hook_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _ = _umbrella_with_staged_sub(tmp_path)
    monkeypatch.delenv(repo_git.ORIGIN_ENV, raising=False)
    assert sorted(repo_git.scoped_staged_files(root)) == ["sub/a.txt", "top.txt"]
    monkeypatch.setenv(repo_git.ORIGIN_ENV, "sub")
    assert repo_git.scoped_staged_files(root) == ["sub/a.txt"]


@pytest.mark.parametrize(
    ("index", "expected"),
    [
        ("", False),
        (".git/index", False),
        ("/repo/.git/index.lock", False),
        ("/repo/.git/next-index-1234.lock", True),
    ],
)
def test_temporary_hook_index(index: str, expected: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_INDEX_FILE", index)
    assert repo_git.temporary_hook_index() is expected


def test_submodule_freshness_errors(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    # a.txt is staged but not committed in the submodule.
    assert repo_git.submodule_freshness_errors(root, ("sub", "missing")) == [
        "sub: has uncommitted or untracked changes"
    ]
    git(sub, "config", "user.email", "test@example.com")
    git(sub, "config", "user.name", "test")
    git(sub, "commit", "-q", "-m", "next")
    assert repo_git.submodule_freshness_errors(root, ("sub",)) == [
        "sub: HEAD is not the gitlink staged in the umbrella"
    ]
    git(root, "add", "sub")
    assert repo_git.submodule_freshness_errors(root, ("sub",)) == []
    (sub / "untracked.txt").write_text("x\n", encoding="utf-8")
    assert repo_git.submodule_freshness_errors(root, ("sub",)) == [
        "sub: has uncommitted or untracked changes"
    ]


def test_submodule_freshness_ignores_plans(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    git(sub, "config", "user.email", "test@example.com")
    git(sub, "config", "user.name", "test")
    git(sub, "commit", "-q", "-m", "next")
    git(root, "add", "sub")
    behind = ["sub: HEAD is not the gitlink staged in the umbrella"]
    dirty = ["sub: has uncommitted or untracked changes"]

    def errors() -> list[str]:
        return repo_git.submodule_freshness_errors(root, ("sub",))

    plan = sub / "plans/a.md"
    plan.parent.mkdir()
    plan.write_text("v1\n", encoding="utf-8")
    assert errors() == []  # untracked
    git(sub, "add", "plans")
    assert errors() == []  # staged
    git(sub, "commit", "-q", "-m", "plan")
    assert errors() == []  # committed ahead of the pointer
    plan.write_text("v2\n", encoding="utf-8")
    assert errors() == []  # modified

    # A nested plans/ and a file moved out of plans/ are ordinary content.
    nested = sub / "core/plans/a.md"
    nested.parent.mkdir(parents=True)
    nested.write_text("x\n", encoding="utf-8")
    assert errors() == dirty
    nested.unlink()
    git(sub, "checkout", "-q", "--", "plans")
    git(sub, "mv", "plans/a.md", "moved.md")
    assert errors() == dirty
    git(sub, "commit", "-q", "-m", "move")
    assert errors() == behind


def test_submodule_freshness_stops_on_an_unknown_pointer(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    git(sub, "reset", "-q", "--hard")
    git(root, "update-index", "--cacheinfo", f"160000,{'1' * 40},sub")
    assert repo_git.submodule_freshness_errors(root, ("sub",)) == [
        "sub: HEAD is not the gitlink staged in the umbrella"
    ]


def test_has_unstaged_change_and_add_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    assert not repo_git.has_unstaged_change(root, "sub/a.txt")
    (sub / "a.txt").write_text("v3\n", encoding="utf-8")
    assert repo_git.has_unstaged_change(root, "sub/a.txt")
    assert repo_git.add_paths(root, ["sub/a.txt", "top.txt"]) == []
    assert not repo_git.has_unstaged_change(root, "sub/a.txt")

    (sub / "a.txt").write_text("v4\n", encoding="utf-8")
    lock = (
        Path(
            subprocess.run(
                ["git", "rev-parse", "--absolute-git-dir"],
                cwd=sub,
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
        )
        / "index.lock"
    )
    lock.write_text("", encoding="utf-8")
    waits: list[float] = []
    monkeypatch.setattr(repo_git.time, "sleep", waits.append)
    failures = repo_git.add_paths(root, ["sub/a.txt"])
    assert [paths for paths, _ in failures] == [["sub/a.txt"]]
    assert waits == list(repo_git.INDEX_LOCK_RETRY_SECONDS)

    # The lock holder finishes while we wait.
    monkeypatch.setattr(repo_git.time, "sleep", lambda _: lock.unlink())
    assert repo_git.add_paths(root, ["sub/a.txt"]) == []
    assert not repo_git.has_unstaged_change(root, "sub/a.txt")


def test_tracked_and_unstaged_in_origin(tmp_path: Path) -> None:
    root, sub = _umbrella_with_staged_sub(tmp_path)
    (sub / "a.txt").write_text("v3\n", encoding="utf-8")
    (sub / "untracked.txt").write_text("x\n", encoding="utf-8")
    tracked = repo_git.tracked_in_origin(root, "sub")
    assert "sub/a.txt" in tracked and "sub/untracked.txt" not in tracked
    assert "sub/a.txt" not in repo_git.tracked_in_origin(root, ".")
    assert repo_git.unstaged_in_origin(root, "sub") == ["sub/a.txt"]
    assert "sub/a.txt" not in repo_git.unstaged_in_origin(root, ".")
