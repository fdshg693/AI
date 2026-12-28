from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
import repo_git  # noqa: E402
from check import check_plans  # noqa: E402
from plans.roots import plan_roots  # noqa: E402

PLAN = """---
type: Plan
status: planning-research
{extra}---

# {name}
"""


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with the real linter and two valid plans, `second` depending on `first`."""
    for name in repo_git._LOCAL_GIT_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(repo_git.ORIGIN_ENV, repo_git.UMBRELLA)
    monkeypatch.setattr(check_plans, "REPO_ROOT", tmp_path)
    plans = tmp_path / "plans"
    (plans / "first").mkdir(parents=True)
    shutil.copy(precommit.REPO_ROOT / check_plans.LINTER, plans)
    first = PLAN.format(name="first", extra="order: 1/2\nblocks:\n  - ../second.md # next\n")
    second = PLAN.format(
        name="second", extra="order: 2/2\ndepends_on:\n  - first/00-overview.md # all steps\n"
    )
    (plans / "first" / "00-overview.md").write_text(first, encoding="utf-8")
    (plans / "second.md").write_text(second, encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", ".")
    _git(
        tmp_path,
        *("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"),
        *("commit", "-q", "--no-verify", "-m", "init"),
    )
    return tmp_path


def _add_submodule(root: Path, name: str) -> Path:
    """A checked-out submodule (only what ``repo_git`` looks at) without a plan folder."""
    sub = root / name
    sub.mkdir()
    _git(sub, "init", "-q")
    with (root / ".gitmodules").open("a", encoding="utf-8") as f:
        f.write(f'[submodule "{name}"]\n\tpath = {name}\n\turl = https://example.invalid/x\n')
    return sub


def _break(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("planning-research", "no-such-status"), encoding="utf-8")


def test_one_target_per_plan() -> None:
    staged = [
        "README.md",
        "plans/single.md",
        "plans/big/01-a.md",
        "plans/big/progress/01-a.md",
        "tools/plans/big/01-a.md",
        "skills/plans/linked.md",
        "templates/core/plans/guides/x.md",
        "plans",
    ]
    assert check_plans.plan_targets(staged, ["plans", "tools/plans"]) == {
        "plans": ["plans/big/00-overview.md", "plans/single.md"],
        "tools/plans": ["tools/plans/big/00-overview.md"],
    }


def test_roots_are_real_folders_of_checked_out_repositories(repo: Path) -> None:
    (_add_submodule(repo, "tools") / "plans").mkdir()
    (_add_submodule(repo, "skills") / "plans").symlink_to(repo / "plans", target_is_directory=True)
    (_add_submodule(repo, "templates") / "core/plans").mkdir(parents=True)
    (repo / "docs/plans").mkdir(parents=True)
    assert plan_roots(repo) == ["plans", "tools/plans"]


def test_a_submodule_commit_lints_its_own_plans(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capfd: pytest.CaptureFixture[str]
) -> None:
    sub = _add_submodule(repo, "tools")
    (sub / "plans").mkdir()
    (sub / "plans/own.md").write_text(PLAN.format(name="own", extra=""), encoding="utf-8")
    _git(sub, "add", ".")
    _break(repo / "plans/second.md")  # the umbrella's plans are not part of this commit
    _git(repo, "add", "plans")
    monkeypatch.setenv(repo_git.ORIGIN_ENV, "tools")
    assert check_plans.main([]) == 0
    _break(sub / "plans/own.md")
    assert check_plans.main([]) == 1
    out = capfd.readouterr().out
    assert "own.md" in out
    assert "second.md" not in out


def test_all_lints_every_root(repo: Path, capfd: pytest.CaptureFixture[str]) -> None:
    sub = _add_submodule(repo, "tools")
    (sub / "plans").mkdir()
    (sub / "plans/own.md").write_text(PLAN.format(name="own", extra=""), encoding="utf-8")
    assert check_plans.main(["--all"]) == 0
    _break(sub / "plans/own.md")
    assert check_plans.main(["--all"]) == 1
    assert "own.md" in capfd.readouterr().out


def test_nothing_staged_passes(repo: Path) -> None:
    assert check_plans.main([]) == 0


def test_a_broken_staged_plan_fails(repo: Path, capfd: pytest.CaptureFixture[str]) -> None:
    _break(repo / "plans/second.md")
    _git(repo, "add", ".")
    assert check_plans.main([]) == 1
    assert "second.md" in capfd.readouterr().out


def test_another_agents_broken_plan_does_not_block(repo: Path) -> None:
    _break(repo / "plans/second.md")
    (repo / "plans/first/01-note.txt").write_text("x", encoding="utf-8")
    _git(repo, "add", "plans/first")
    assert check_plans.main([]) == 0


def test_deleting_a_plan_reports_the_plan_that_depends_on_it(
    repo: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    _git(repo, "rm", "-rq", "plans/first")
    assert check_plans.main([]) == 1
    assert "second.md" in capfd.readouterr().out


def test_the_task_runs_for_plans_of_every_repository() -> None:
    def names(path: str, origin: str) -> set[str]:
        paths = [PurePosixPath(path)]
        return {t.name for t in precommit.select(precommit.CHECK_TASKS, paths, origin)}

    assert "plans-check" in names("plans/big/progress/01-a.md", ".")
    assert "plans-check" in names("plans/single.md", ".")
    assert "plans-check" in names("tools/plans/big/01-a.md", "tools")
    assert "plans-check" not in names("templates/core/plans/guides/x.md", "templates")
