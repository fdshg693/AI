from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import update_locks as ul  # noqa: E402
from check.update_locks import Change  # noqa: E402


@pytest.mark.parametrize(
    ("version", "bound"),
    [("2.53.0", "3"), ("0.52.1", "0.53"), ("0.0.32", "0.1"), ("2026.7.19", None)],
)
def test_upper_bound(version: str, bound: str | None) -> None:
    assert ul.upper_bound(version) == bound


def test_crosses() -> None:
    assert ul.crosses("0.16.2", "0.17.0")
    assert ul.crosses("2.9", "3.0.1")
    assert not ul.crosses("2.9", "2.10")
    assert not ul.crosses("2026.3", "2027.1")


def test_parses_changes_of_dry_and_real_runs() -> None:
    output = (
        "Resolved 3 packages in 1s\n"
        "Update openai v2.53.0 -> v2.54.0\n"
        "Updated urllib3 v2.7.0 -> v2.8.1\n"
        "Update beartype v0.22.9, v0.23.1 -> v0.23.1\n"
        "Add meteorjson v3.13.0\nRemove tqdm v4.70.0\n"
    )
    assert ul.parse_changes(output) == [
        Change("openai", "2.53.0", "2.54.0"),
        Change("urllib3", "2.7.0", "2.8.1"),
    ]


def _python_root(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text(
        '[tool.uv]\nexclude-newer = "7 days"\nexclude-newer-package = { sdk = false }\n'
    )
    lock = "version = 1\n"
    for name, version in (("web", "1.2.0"), ("held", "1.0"), ("sdk", "0.2.1"), ("tz", "2026.1")):
        lock += (
            f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
            'source = { registry = "https://pypi.org/simple" }\n'
        )
    lock += '[[package]]\nname = "member"\nversion = "1"\nsource = { editable = "member" }\n'
    (tmp_path / "uv.lock").write_text(lock)
    return tmp_path


def _fake_uv(monkeypatch: pytest.MonkeyPatch, bounded: str, newest: str) -> list[list[str]]:
    calls: list[list[str]] = []

    def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        output = newest if "--upgrade" in command else bounded
        return subprocess.CompletedProcess(command, 0, "", output)

    monkeypatch.setattr(ul, "run", run)
    return calls


def test_python_plan_bounds_every_package_and_explains_the_rest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = _fake_uv(
        monkeypatch,
        "Update web v1.2.0 -> v1.3.0\n",
        "Update web v1.2.0 -> v2.0.0\nUpdate held v1.0 -> v1.1\nUpdate sdk v0.2.1 -> v0.2.2\n",
    )
    plan = ul.python_plan(_python_root(tmp_path), ["held"])
    assert plan.arguments == ["--upgrade-package", "tz", "--upgrade-package", "web<2"]
    assert plan.updates == [Change("web", "1.2.0", "1.3.0")]
    assert plan.violations == []
    assert {s.change.name: s.reason for s in plan.skipped} == {
        "web": "major",
        "held": "monthly_hold",
        "sdk": "exempt from the cooldown",
    }
    assert all("--dry-run" in call for call in calls)


def test_a_major_pulled_in_by_another_package_stops_before_writing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls = _fake_uv(monkeypatch, "Update held v1.0 -> v2.0\n", "Update held v1.0 -> v2.0\n")
    monkeypatch.setattr(ul, "REPO_ROOT", _python_root(tmp_path))
    monkeypatch.setattr(ul, "held_names", lambda ecosystem: ["held"])
    assert ul.main(["python"]) == 1
    assert "held 1.0 -> 2.0" in capsys.readouterr().err
    assert all("--dry-run" in call for call in calls)


LOCK = """---
lockfileVersion: '9.0'
importers:
  .:
    packageManagerDependencies:
      pnpm: {{specifier: 12.29.0, version: 12.29.0}}
---
lockfileVersion: '9.0'
importers:
  .:
    dependencies:
      react: {{specifier: ^19.0.0, version: {react}(peer@1.0.0)}}
  tools/x:
    devDependencies:
      '@ai-sdk/openai': {{specifier: ^4.0.0, version: {ai}}}
      local: {{specifier: 'workspace:*', version: 'link:../local'}}
"""


def test_npm_violations() -> None:
    before = LOCK.format(react="19.2.8", ai="4.0.1")
    held = ["@ai-sdk/*"]
    assert ul.npm_violations(before, LOCK.format(react="19.3.1", ai="4.0.1"), held) == []
    assert ul.npm_violations(before, LOCK.format(react="20.0.0", ai="4.0.1"), held) == [
        ".: react 19.2.8 -> 20.0.0"
    ]
    assert ul.npm_violations(before, LOCK.format(react="19.2.8", ai="4.0.2"), held) == [
        "tools/x: @ai-sdk/openai 4.0.1 -> 4.0.2"
    ]


def test_npm_plan_splits_held_packages(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data = {
        "react": {"current": "19.2.8", "latest": "19.3.1"},
        "ai@7.0.1": {"current": "7.0.1", "latest": "7.1.0"},
        "@ai-sdk/openai": {"current": "4.0.1", "latest": "4.0.2"},
        "deprecated": {"current": "1.0.0", "latest": "1.0.0", "isDeprecated": True},
    }
    monkeypatch.setattr(
        ul, "run", lambda c, cwd: subprocess.CompletedProcess(c, 1, json.dumps(data), "")
    )
    plan = ul.npm_plan(tmp_path, ["ai", "@ai-sdk/*"])
    assert plan.updates == [Change("react", "19.2.8", "19.3.1")]
    assert [s.change.name for s in plan.skipped] == ["@ai-sdk/openai", "ai"]
    assert plan.arguments == ["!ai", "!@ai-sdk/*"]


def test_npm_plan_reports_a_failed_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ul, "run", lambda c, cwd: subprocess.CompletedProcess(c, 1, "", "offline"))
    with pytest.raises(RuntimeError, match="offline"):
        ul.npm_plan(tmp_path, [])


def test_apply_npm_restores_everything_when_it_went_too_far(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = LOCK.format(react="19.2.8", ai="4.0.1")
    (tmp_path / "pnpm-lock.yaml").write_text(before)
    (tmp_path / "tools/x").mkdir(parents=True)
    for folder in (tmp_path, tmp_path / "tools/x"):
        (folder / "package.json").write_text("{}")

    def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        (cwd / "pnpm-lock.yaml").write_text(LOCK.format(react="20.0.0", ai="4.0.1"))
        (cwd / "package.json").write_text('{"changed": true}')
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(ul, "run", run)
    with pytest.raises(RuntimeError, match="react 19.2.8 -> 20.0.0"):
        ul.apply_npm(tmp_path, ul.Plan(), [])
    assert (tmp_path / "pnpm-lock.yaml").read_text() == before
    assert (tmp_path / "package.json").read_text() == "{}"
