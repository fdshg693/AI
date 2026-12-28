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


def deny_rules(monkeypatch: pytest.MonkeyPatch, capsys, tmp_path: Path, *extra: str) -> list[str]:
    """The --disallowedTools rules of the command main() would run."""
    plugin = tmp_path / "plugin"
    (plugin / ".claude-plugin").mkdir(parents=True)
    (plugin / ".claude-plugin/plugin.json").write_text('{"name": "demo"}', encoding="utf-8")
    monkeypatch.setattr(rd.shutil, "which", lambda _: "claude")
    built: list[list[str]] = []
    real = rd.build_command
    monkeypatch.setattr(rd, "build_command", lambda *a: built.append(real(*a)) or built[-1])
    argv = ["--plugin-dir", str(plugin), "--prompt", "x", "--workdir", str(tmp_path / "w")]
    assert rd.main([*argv, "--dry-run", *extra]) == 0
    capsys.readouterr()
    cmd = built[0]
    assert "claude" not in cmd[cmd.index("--allowedTools") + 1]
    return cmd[cmd.index("--disallowedTools") + 1].split(",")


def test_external_writes_denied_in_both_shells(monkeypatch, capsys, tmp_path) -> None:
    rules = deny_rules(monkeypatch, capsys, tmp_path)
    bash = {r.removeprefix("Bash") for r in rules if r.startswith("Bash(")}
    powershell = {r.removeprefix("PowerShell") for r in rules if r.startswith("PowerShell(")}
    assert {"(git push:*)", "(gh api:*)", "(rm -rf:*)"} <= bash
    # The recursive form of Remove-Item exists only in PowerShell.
    assert powershell - bash == {"(Remove-Item *-r*)"}
    assert bash <= powershell


def test_nested_claude_denied_by_default(monkeypatch, capsys, tmp_path) -> None:
    rules = deny_rules(monkeypatch, capsys, tmp_path)
    assert {"Bash(claude:*)", "PowerShell(claude:*)"} <= set(rules)
    assert set(rd.EXTERNAL_WRITE_DENY) <= set(rules)


def test_allow_nested_claude_still_denies_permission_bypass(monkeypatch, capsys, tmp_path) -> None:
    rules = deny_rules(monkeypatch, capsys, tmp_path, "--allow-nested-claude")
    assert not {"Bash(claude:*)", "PowerShell(claude:*)"} & set(rules)
    for shell in ("Bash", "PowerShell"):
        for word in ("dangerously-skip-permissions", "bypassPermissions"):
            assert f"{shell}(claude *{word}*)" in rules
    assert set(rd.EXTERNAL_WRITE_DENY) <= set(rules)


SAFE = "--max-budget-usd 0.1 --tools Read,Grep,Glob"


@pytest.mark.parametrize(
    "command",
    [
        f'claude -p {SAFE} "hi"',
        f'claude --model haiku {SAFE} --print "hi" 2>&1 | head',
        'claude -p --max-budget-usd=0.1 --tools="Read,Grep" "hi"',
        'claude -p --max-budget-usd 0.1 --tools Read Glob --model haiku "hi"',
        'claude -p --max-budget-usd 0.1 --tools "" "hi"',
        f'claude -p "{"x" * 300}" {SAFE}',
        "claude --version",
        "claude mcp --help",
        "mkdir -p /tmp/claude",
        "mkdir -p out && claude --version",
        "git log -p -- claude",
    ],
)
def test_no_nested_claude_warning(command: str) -> None:
    assert summarize(tool_use("Bash", command=command))["warnings"] == []


@pytest.mark.parametrize(
    ("command", "problem"),
    [
        ("claude -p hi", "no --max-budget-usd; no --tools:"),
        ("claude -p --tools Read hi.", "--tools not read-only (hi.)"),
        ("claude -p --tools Read,Grep", "no --max-budget-usd:"),
        ("claude -p --max-budget-usd 1 'hi'", "no --tools:"),
        ("claude -p --max-budget-usd 1 --allowedTools Read 'hi'", "no --tools:"),
        ("claude -p --max-budget-usd 1 --tools default", "--tools not read-only (default)"),
        ("claude -p --max-budget-usd 1 --tools Read,Bash", "--tools not read-only (Bash)"),
        ("claude -p --max-budget-usd 1 --tools Read Bash", "--tools not read-only (Bash)"),
        ("claude --model haiku -p hi", "no --max-budget-usd; no --tools:"),
        ("cd x && claude -p hi", "no --max-budget-usd; no --tools:"),
        ("X=1 timeout 5 /opt/bin/claude -p hi", "no --max-budget-usd; no --tools:"),
        ("echo hi | claude --print", "no --max-budget-usd; no --tools:"),
        (f"claude {'--verbose ' * 40} -p hi", "no --max-budget-usd; no --tools:"),
        (f"claude -p {SAFE} 'a'; claude -p 'b'", "no --max-budget-usd; no --tools:"),
    ],
)
@pytest.mark.parametrize("shell", ["Bash", "PowerShell"])
def test_nested_claude_warning(shell: str, command: str, problem: str, capsys) -> None:
    report = summarize(tool_use(shell, command=command))
    assert len(report["warnings"]) == 1
    assert problem in report["warnings"][0]
    rd.print_report(report, Path("x"))
    assert "warnings: 1\n  - nested claude: " in capsys.readouterr().out


def test_denied_call_is_not_warned_about() -> None:
    command = "claude -p hi"
    denial = {"tool_name": "Bash", "tool_use_id": "t1", "tool_input": {"command": command}}
    result = {"type": "result", "subtype": "success", "permission_denials": [denial]}
    denied = tool_use("Bash", "t1", command=command)
    assert summarize(denied, result)["warnings"] == []
    # The same command run again under another id did run.
    assert len(summarize(denied, tool_use("Bash", "t2", command=command), result)["warnings"]) == 1


def test_denials_of_every_result_event_are_kept() -> None:
    """A background agent makes the stream end with a second result event."""
    command = "claude -p hi"
    denial = {"tool_name": "Bash", "tool_use_id": "t1", "tool_input": {"command": command}}
    report = summarize(
        tool_use("Bash", "t1", command=command),
        {"type": "result", "subtype": "success", "result": "a", "permission_denials": [denial]},
        {"type": "result", "subtype": "success", "result": "b", "permission_denials": []},
    )
    assert len(report["permission_denials"]) == 1
    assert report["warnings"] == []
    assert report["final"] == "b"
