from __future__ import annotations

import datetime as dt
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import run_workspace_tests as rwt  # noqa: E402
from check import ci_budget  # noqa: E402
from check.ci_budget import SEPARATE_JOB_MEMBERS  # noqa: E402

WORKFLOW = rwt.REPO_ROOT / ".github" / "workflows" / "umbrella-check.yml"
XDIST = '[dependency-groups]\ndev = ["pytest>=9", "pytest-xdist>=3.8.0"]\n'
NO_XDIST = '[dependency-groups]\ndev = ["pytest>=9", { include-group = "lint" }]\nlint = ["ruff"]\n'

TODAY = dt.date(2026, 12, 25)


@pytest.fixture(autouse=True)
def _outside_github_actions(monkeypatch):
    """These tests run in CI too, and must not write to the summary of the real job."""
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)


@pytest.fixture
def run_member(tmp_path, monkeypatch):
    """Run main() on a member "a" whose tests take the given time."""

    def run(seconds: float, code: int = 0) -> int:
        (tmp_path / "a").mkdir()
        clock = iter([0.0, seconds])
        monkeypatch.setattr(rwt, "REPO_ROOT", tmp_path)
        monkeypatch.setattr(rwt.time, "monotonic", lambda: next(clock))
        monkeypatch.setattr(
            rwt.subprocess, "run", lambda *args, **kw: subprocess.CompletedProcess(args, code)
        )
        return rwt.main(["a"])

    return run


def runner_commands() -> list[list[str]]:
    """The arguments of every run_workspace_tests call in the workflow."""
    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    lines = [
        line
        for job in workflow["jobs"].values()
        for step in job["steps"]
        for line in step.get("run", "").splitlines()
    ]
    marker = "check.run_workspace_tests"
    return [line.split(marker, 1)[1].split() for line in lines if marker in line]


def test_separate_members_are_workspace_members():
    assert set(SEPARATE_JOB_MEMBERS) <= {*rwt.workspace_members(), *rwt.EXTRA_DIRS}


def test_ci_runs_every_member_somewhere():
    commands = runner_commands()
    assert ["--skip-separate-jobs"] in commands
    named = {arg for command in commands for arg in command}
    assert set(SEPARATE_JOB_MEMBERS) <= named


def test_select_targets():
    everything = rwt.select_targets([], skip_separate_jobs=False)
    assert everything == [*rwt.workspace_members(), *rwt.EXTRA_DIRS]
    shared = rwt.select_targets([], skip_separate_jobs=True)
    assert set(everything) - set(shared) == set(SEPARATE_JOB_MEMBERS)
    assert rwt.select_targets(["a"], skip_separate_jobs=False) == ["a"]


@pytest.mark.parametrize(
    ("pyproject", "workers", "parallel"),
    [(XDIST, 4, True), (XDIST, None, False), (NO_XDIST, 4, False), ("", 4, False)],
)
def test_workers_are_passed_only_to_members_with_xdist(tmp_path, pyproject, workers, parallel):
    (tmp_path / "pyproject.toml").write_text(pyproject, encoding="utf-8")
    command = rwt.pytest_command(tmp_path, workers)
    assert (command[-4:] == ["-n", "4", "--dist", "worksteal"]) is parallel
    assert ("-n" in command) is parallel


def test_packages_outside_the_workspace_bring_their_own_dependencies(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\n[project.optional-dependencies]\nbuild = ["b"]\n'
        '[dependency-groups]\ndev = ["pytest>=9"]\n',
        encoding="utf-8",
    )
    command = rwt.pytest_command(tmp_path, None, standalone=True)
    assert command[:3] == ["uv", "run", "--no-project"]
    assert f"{tmp_path}[build]" in command
    assert command[command.index("--with") + 1] == "pytest>=9"


def test_standalone_packages_are_the_excluded_ones():
    data = tomllib.loads((rwt.REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert set(rwt.STANDALONE_DIRS) <= set(data["tool"]["uv"]["workspace"]["exclude"])


def test_paths_and_skip_cannot_be_combined():
    with pytest.raises(SystemExit):
        rwt.main(["--skip-separate-jobs", "a"])


@pytest.mark.parametrize(("code", "expected"), [(0, 0), (rwt.NO_TESTS_COLLECTED, 0), (1, 1)])
def test_exit_code(tmp_path, monkeypatch, code, expected):
    (tmp_path / "a").mkdir()
    monkeypatch.setattr(rwt, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        rwt.subprocess, "run", lambda *args, **kw: subprocess.CompletedProcess(args, code)
    )
    assert rwt.main(["a"]) == expected


def test_missing_directory_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(rwt, "REPO_ROOT", tmp_path)
    assert rwt.main(["missing"]) == 1


@pytest.mark.parametrize("code", [0, 1, -9])
@pytest.mark.parametrize("prefix", ["", "2026-12-25T10:00:00.0000000Z ", "job\tstep\t2026-12-25Z "])
def test_result_line_round_trip(code, prefix):
    result = rwt.Result("tools/skill-tools", code, 54)
    assert rwt.parse_line(prefix + result.line() + "\n") == result


def test_result_line_format_is_stable():
    assert rwt.Result("a/b", 0, 12).line() == "a/b: ok in 12s"
    assert rwt.Result("a/b", 2, 12).line() == "a/b: FAILED (exit 2) in 12s"


@pytest.mark.parametrize("line", ["", "174 passed in 12.34s", "All 3 member(s) passed."])
def test_other_lines_are_not_results(line):
    assert rwt.parse_line(line) is None


def test_exceptions_are_valid():
    assert set(ci_budget.LIMIT_EXCEPTIONS) <= {*rwt.workspace_members(), *rwt.EXTRA_DIRS}
    for exception in ci_budget.LIMIT_EXCEPTIONS.values():
        assert exception.seconds > ci_budget.MEMBER_LIMIT_SECONDS
        assert exception.reason


def test_limit_warning(monkeypatch):
    exception = ci_budget.LimitException(100, "slow", TODAY)
    monkeypatch.setitem(ci_budget.LIMIT_EXCEPTIONS, "slow", exception)
    assert rwt.result_warnings(rwt.Result("a", 0, 60), TODAY) == []
    assert rwt.result_warnings(rwt.Result("slow", 0, 100), TODAY) == []
    [warning] = rwt.result_warnings(rwt.Result("a", 0, 61), TODAY)
    for part in ("a:", "61s", "60s", rwt.POLICY_DOC):
        assert part in warning
    assert len(rwt.result_warnings(rwt.Result("slow", 0, 101), TODAY)) == 1


def test_exception_past_its_review_date_warns(monkeypatch):
    exception = ci_budget.LimitException(100, "slow", TODAY)
    monkeypatch.setitem(ci_budget.LIMIT_EXCEPTIONS, "slow", exception)
    [warning] = rwt.result_warnings(rwt.Result("slow", 0, 1), TODAY + dt.timedelta(days=1))
    assert "due for review by 2026-12-25" in warning


def test_warning_and_summary_in_github_actions(tmp_path, monkeypatch, capsys, run_member):
    summary = tmp_path / "summary.md"
    summary.write_text("before\n", encoding="utf-8")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert run_member(75) == 0
    lines = capsys.readouterr().out.splitlines()
    end = lines.index("::endgroup::")
    assert lines[end + 1] == "a: ok in 75s"
    assert lines[end + 2].startswith("::warning::a: tests took 75s")
    text = summary.read_text(encoding="utf-8")
    assert text.startswith("before\n")
    assert "| a | ok | 75s | 60s | ⚠️ over |" in text


def test_summary_is_written_when_a_member_fails(tmp_path, monkeypatch, run_member):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    assert run_member(5, code=1) == 1
    assert "| a | FAILED (exit 1) | 5s | 60s |  |" in summary.read_text(encoding="utf-8")


def test_warning_outside_github_actions_is_a_plain_line(capsys, run_member):
    assert run_member(75) == 0
    out = capsys.readouterr().out
    assert "\nwarning: a: tests took 75s" in out
    assert "::warning::" not in out
