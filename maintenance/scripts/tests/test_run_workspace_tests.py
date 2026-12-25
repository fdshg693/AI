from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import run_workspace_tests as rwt  # noqa: E402
from check.ci_budget import SEPARATE_JOB_MEMBERS  # noqa: E402

WORKFLOW = rwt.REPO_ROOT / ".github" / "workflows" / "umbrella-check.yml"
XDIST = '[dependency-groups]\ndev = ["pytest>=9", "pytest-xdist>=3.8.0"]\n'
NO_XDIST = '[dependency-groups]\ndev = ["pytest>=9", { include-group = "lint" }]\nlint = ["ruff"]\n'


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
