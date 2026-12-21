from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
from release import sync_uv_lock  # noqa: E402

AI = Path(__file__).resolve().parents[3]
STALE = subprocess.CompletedProcess(["uv"], 1, "", "needs to be updated")
OK = subprocess.CompletedProcess(["uv"], 0, "", "")


@pytest.fixture(autouse=True)
def _no_hook_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("GIT_INDEX_FILE", "GIT_DIR", "PRECOMMIT_ORIGIN"):
        monkeypatch.delenv(name, raising=False)


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


@pytest.fixture
def root(tmp_path: Path) -> Path:
    git(tmp_path, "init", "-q")
    (tmp_path / ".gitmodules").write_text(
        '[submodule "tools"]\n\tpath = tools\n\turl = u\n[submodule "site"]\n\tpath = site\n\turl = u\n'
    )
    (tmp_path / "pyproject.toml").write_text('[tool.uv.workspace]\nmembers = ["tools/x"]\n')
    (tmp_path / "uv.lock").write_text("old\n")
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools/.git").write_text("")
    git(tmp_path, "add", "pyproject.toml", "uv.lock")
    git(tmp_path, "commit", "-q", "-m", "init", "--no-verify")
    return tmp_path


def fake_uv(monkeypatch: pytest.MonkeyPatch, *, stale: bool, fails: bool = False) -> None:
    def run(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
        if args:
            return STALE if stale else OK
        (root / "uv.lock").write_text("half\n" if fails else "new\n")
        return subprocess.CompletedProcess(["uv"], 2, "", "no network") if fails else OK

    monkeypatch.setattr(sync_uv_lock, "_uv_lock", run)


def test_member_submodules_follow_the_workspace_members(root: Path) -> None:
    assert sync_uv_lock.member_submodules(root) == ("tools",)


def test_lefthook_globs_cover_every_member_submodule() -> None:
    jobs = yaml.safe_load((AI / "lefthook.yml").read_text(encoding="utf-8"))["pre-commit"]["jobs"]
    globs = {job["name"]: set(job.get("glob", ())) for job in jobs}
    needed = {"pyproject.toml", *sync_uv_lock.member_submodules(AI)}
    assert globs["uv lock"] == needed
    assert needed <= globs["maintenance/scripts precommit preflight"]


def test_up_to_date_lock_is_left_alone(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_uv(monkeypatch, stale=False)
    assert "up to date" in sync_uv_lock.sync(root)
    assert git(root, "diff", "--cached", "--name-only") == ""


def test_stale_lock_is_relocked_and_staged(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_uv(monkeypatch, stale=True)
    (root / "uv.lock").write_text("left by uv run\n")
    assert sync_uv_lock.preflight_errors(root) == []
    sync_uv_lock.sync(root)
    assert git(root, "show", ":uv.lock") == "new\n"


def test_valid_unstaged_lock_is_staged(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_uv(monkeypatch, stale=False)
    (root / "uv.lock").write_text("left by uv run\n")
    sync_uv_lock.sync(root)
    assert git(root, "show", ":uv.lock") == "left by uv run\n"


def test_failed_lock_restores_the_file(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_uv(monkeypatch, stale=True, fails=True)
    with pytest.raises(RuntimeError, match="no network"):
        sync_uv_lock.sync(root)
    assert (root / "uv.lock").read_text() == "old\n"
    assert git(root, "diff", "--cached", "--name-only") == ""


def test_preflight_stops_on_a_missing_member_submodule(root: Path) -> None:
    (root / "tools/.git").unlink()
    assert "tools: not checked out" in sync_uv_lock.preflight_errors(root)[0]


def test_preflight_stops_on_an_unstaged_root_manifest(root: Path) -> None:
    (root / "pyproject.toml").write_text("# edited\n")
    assert "pyproject.toml has unstaged changes" in sync_uv_lock.preflight_errors(root)[0]


def test_preflight_stops_on_a_partially_staged_lock(root: Path) -> None:
    (root / "uv.lock").write_text("staged\n")
    git(root, "add", "uv.lock")
    (root / "uv.lock").write_text("unstaged\n")
    assert "uv.lock is staged and also" in sync_uv_lock.preflight_errors(root)[0]


@pytest.mark.parametrize("stale", [True, False])
def test_preflight_stops_a_path_limited_commit_only_when_the_lock_changes(
    root: Path, monkeypatch: pytest.MonkeyPatch, stale: bool
) -> None:
    fake_uv(monkeypatch, stale=stale)
    monkeypatch.setattr(sync_uv_lock.repo_git, "temporary_hook_index", lambda: True)
    errors = sync_uv_lock.preflight_errors(root)
    assert bool(errors) == stale
    assert not errors or "path-limited commit" in errors[0]


def test_lock_phase_runs_only_for_the_umbrella_and_not_with_all(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths = [precommit.PurePosixPath("mcps")]
    assert [t.name for t in precommit.select(precommit.LOCK_TASKS, paths, ".")] == ["uv-lock"]
    assert precommit.select(precommit.LOCK_TASKS, paths, "tools") == []
    assert precommit.select(precommit.LOCK_TASKS, [precommit.PurePosixPath("site")], ".") == []

    def unexpected(_tasks: object) -> int:
        raise AssertionError("lock --all must not run tasks")

    monkeypatch.setattr(precommit, "run", unexpected)
    assert precommit.main(["lock", "--all"]) == 0
