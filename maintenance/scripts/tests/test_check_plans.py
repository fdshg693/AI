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


def _break(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("planning-research", "no-such-status"), encoding="utf-8")


def test_one_target_per_plan() -> None:
    staged = [
        "README.md",
        "plans/single.md",
        "plans/big/01-a.md",
        "plans/big/progress/01-a.md",
        "templates/core/plans/guides/x.md",
        "plans",
    ]
    assert check_plans.plan_targets(staged) == ["plans/big/00-overview.md", "plans/single.md"]


def test_nothing_staged_passes(repo: Path) -> None:
    assert check_plans.main() == 0


def test_a_broken_staged_plan_fails(repo: Path, capfd: pytest.CaptureFixture[str]) -> None:
    _break(repo / "plans/second.md")
    _git(repo, "add", ".")
    assert check_plans.main() == 1
    assert "second.md" in capfd.readouterr().out


def test_another_agents_broken_plan_does_not_block(repo: Path) -> None:
    _break(repo / "plans/second.md")
    (repo / "plans/first/01-note.txt").write_text("x", encoding="utf-8")
    _git(repo, "add", "plans/first")
    assert check_plans.main() == 0


def test_deleting_a_plan_reports_the_plan_that_depends_on_it(
    repo: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    _git(repo, "rm", "-rq", "plans/first")
    assert check_plans.main() == 1
    assert "second.md" in capfd.readouterr().out


def test_the_task_runs_for_plans_of_the_umbrella_only() -> None:
    def names(path: str) -> set[str]:
        return {t.name for t in precommit.select(precommit.CHECK_TASKS, [PurePosixPath(path)])}

    assert "plans-check" in names("plans/big/progress/01-a.md")
    assert "plans-check" in names("plans/single.md")
    assert "plans-check" not in names("templates/core/plans/guides/x.md")
