"""Pin how run_dogfood reads the stream-json and builds the claude command.

claude itself is never started.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPTS = Path(__file__).resolve().parents[3] / "maintenance/plugin/skills/skill-dogfooding/scripts"
sys.path.insert(0, str(SCRIPTS))

import run_dogfood as rd  # noqa: E402

INIT = {
    "type": "system",
    "subtype": "init",
    "skills": ["demo:auto"],
    "slash_commands": ["demo:auto", "demo:manual", "compact"],
}


def tool_use(name: str, tool_id: str = "t1", **inp: Any) -> dict[str, Any]:
    block = {"type": "tool_use", "id": tool_id, "name": name, "input": inp}
    return {"type": "assistant", "message": {"content": [block]}}


def summarize(*events: dict[str, Any], expect: str | None = None, prompt: str = "") -> dict:
    return rd.summarize([json.dumps(e) for e in (INIT, *events)], expect, "demo", prompt)


@pytest.mark.parametrize("expect", ["demo:auto", "auto"])
def test_skill_tool_invocation(expect: str, capsys) -> None:
    report = summarize(tool_use("Skill", skill="demo:auto"), expect=expect, prompt="do it")
    assert report["expected_skill_invoked"] is True
    assert report["expected_skill_invoked_via"] == "skill-tool"
    rd.print_report(report, Path("x"))
    assert f"expected skill {expect}: INVOKED\n" in capsys.readouterr().out


@pytest.mark.parametrize("expect", ["demo:manual", "manual"])
@pytest.mark.parametrize("prompt", ["/demo:manual do it", "/manual do it", "/demo:manual\n\n---"])
def test_slash_invocation(expect: str, prompt: str, capsys) -> None:
    report = summarize(expect=expect, prompt=prompt)
    assert report["expected_skill_invoked"] is True
    assert report["expected_skill_invoked_via"] == "slash-command"
    rd.print_report(report, Path("x"))
    assert f"expected skill {expect}: INVOKED (slash command)\n" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("expect", "prompt"),
    [
        ("demo:nosuch", "/demo:nosuch do it"),  # not in slash_commands
        ("demo:manual", "/demo:auto do it"),  # another skill
        ("demo:manual", "/other:manual do it"),  # another plugin
        ("demo:manual", "please run /demo:manual"),  # not at the start
        ("compact", "/compact"),  # built-in command, not a skill of the plugin
        ("demo:manual", ""),
    ],
)
def test_not_invoked(expect: str, prompt: str, capsys) -> None:
    report = summarize(expect=expect, prompt=prompt)
    assert report["expected_skill_invoked"] is False
    assert report["expected_skill_invoked_via"] is None
    rd.print_report(report, Path("x"))
    assert f"expected skill {expect}: NOT INVOKED\n" in capsys.readouterr().out


def test_no_expected_skill() -> None:
    assert summarize(prompt="/demo:manual x")["expected_skill_invoked"] is None
