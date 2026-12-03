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
