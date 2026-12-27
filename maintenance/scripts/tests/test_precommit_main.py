from __future__ import annotations

import sys
import types
from pathlib import Path, PurePosixPath

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402


def test_umbrella_only_tasks_are_skipped_for_a_submodule_origin() -> None:
    paths = [PurePosixPath("registry/ai-tools.yaml"), PurePosixPath("tools/x/main.py")]
    umbrella = {t.name for t in precommit.select(precommit.FIX_TASKS, paths, ".")}
    sub = {t.name for t in precommit.select(precommit.FIX_TASKS, paths, "tools")}
    assert {"marketplace", "readme-tools-section", "registry-compat"} <= umbrella
    assert not any(t.umbrella_only for t in precommit.FIX_TASKS if t.name in sub)
    assert "tool-version-bump" in sub
    every = precommit.select(precommit.FIX_TASKS, None, "tools")
    assert len(every) == len(precommit.FIX_TASKS)


@pytest.mark.parametrize("pointer", ["workflow", "chat-skills"])
def test_a_pointer_update_refreshes_the_aggregate_outputs(pointer: str) -> None:
    selected = precommit.select(precommit.FIX_TASKS, [PurePosixPath(pointer)], ".")
    assert {"marketplace", "skill-catalog"} <= {t.name for t in selected}
    assert pointer in precommit.GITLINKS


@pytest.mark.parametrize(
    ("origin", "path"),
    [
        ("workflow", "workflow/agentflow-workflows/src/agentflow_workflows/cli.py"),
        ("agent-compat", "agent-compat/logs/agent-logs/agent_logs/cli.py"),
    ],
)
def test_registered_tools_outside_tools_are_version_bumped(origin: str, path: str) -> None:
    selected = precommit.select(precommit.FIX_TASKS, [PurePosixPath(path)], origin)
    assert "tool-version-bump" in {t.name for t in selected}


def test_model_refs_check_runs_on_submodule_commits_with_staged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    selected = precommit.select(precommit.CHECK_TASKS, [PurePosixPath("skills/x.md")], "skills")
    task = next(t for t in selected if t.name == "model-refs-check")
    seen: list[list[str]] = []
    fake = types.SimpleNamespace(main=lambda argv: seen.append(argv) or 0)
    monkeypatch.setitem(sys.modules, task.module, fake)
    assert precommit.invoke(task) == 0
    assert seen == [["--staged"]]


def test_a_crashing_task_fails_without_stopping_the_rest(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    ran: list[str] = []

    def boom() -> None:
        raise FileNotFoundError("missing input")

    def ok() -> int:
        ran.append("ok")
        return 0

    monkeypatch.setitem(sys.modules, "fake_boom", types.SimpleNamespace(main=boom))
    monkeypatch.setitem(sys.modules, "fake_ok", types.SimpleNamespace(main=ok))
    tasks = [precommit.Task("boom", "fake_boom", ()), precommit.Task("ok", "fake_ok", ())]

    assert precommit.run(tasks) == 1

    assert ran == ["ok"]
    err = capsys.readouterr()
    assert "FileNotFoundError: missing input" in err.err
    assert "[precommit] boom: FAILED (1)" in err.out
