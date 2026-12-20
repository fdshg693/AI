from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import jscpd  # noqa: E402


def clone(root: Path, first: str, second: str) -> dict:
    return {
        "firstFile": {"name": str(root / first), "start": 10, "end": 30},
        "secondFile": {"name": str(root / second), "start": 5, "end": 25},
        "lines": 21,
        "tokens": 150,
        "format": "python",
    }


def test_parse_emits_one_finding_per_side(tmp_path: Path) -> None:
    report = {"duplicates": [clone(tmp_path, "tools/a/x.py", "tools/b/y.py")]}
    first, second = jscpd.parse(report, tmp_path)
    assert (first.path, first.line, first.category, first.value) == (
        "tools/a/x.py",
        10,
        "duplication",
        21.0,
    )
    assert "tools/b/y.py:5-25" in first.message
    assert (second.path, second.line) == ("tools/b/y.py", 5)
    assert "tools/a/x.py:10-30" in second.message


def test_copies_between_skills_are_intentional(tmp_path: Path) -> None:
    across = clone(
        tmp_path,
        "skills/plugins/topics/skills/a/scripts/fetch.py",
        "skills/plugins/cc-knowledge/skills/b/scripts/fetch.py",
    )
    within = clone(
        tmp_path,
        "skills/plugins/topics/skills/a/scripts/one.py",
        "skills/plugins/topics/skills/a/scripts/two.py",
    )
    findings = jscpd.parse({"duplicates": [across, within]}, tmp_path)
    assert [f.category for f in findings] == [
        "intentional-copy",
        "intentional-copy",
        "duplication",
        "duplication",
    ]


def test_copies_between_distribution_units_are_intentional(tmp_path: Path) -> None:
    for manifest in ("tools/a/pyproject.toml", "tools/b/package.json", "package.json"):
        (tmp_path / manifest).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / manifest).write_text("", encoding="utf-8")
    skill = "skills/plugins/topics/skills/a/scripts/fetch.py"
    kilo = "agent-compat/hooks/agent-tooling/agent_tooling/adapters/kilo"

    def intentional(first: str, second: str) -> bool:
        return jscpd.is_intentional_copy(first, second, tmp_path)

    assert intentional("tools/a/core/x.py", "tools/b/src/y.ts")
    assert intentional(skill, "infra/scripts/fetch.py")
    assert intentional("workflow/.claude/skills/d/scripts/d.py", "tools/a/env.py")
    assert intentional(f"{kilo}/one.ts", f"{kilo}/two.ts")
    assert not intentional("tools/a/core/x.py", "tools/a/cli.py")
    # Not distributed by itself: the umbrella's manifest is not a package.
    assert not intentional("infra/scripts/x.py", "tools/a/core/x.py")
    assert not intentional(f"{kilo}/one.py", f"{kilo}/two.py")


def test_skip_patterns() -> None:
    assert jscpd.is_skipped("tools/x/tests/test_a.py")
    assert jscpd.is_skipped("maintenance/scripts/tests/helper.py")
    assert jscpd.is_skipped("site/app/src/a.test.ts")
    assert jscpd.is_skipped("templates/core/vault/tool.py")
    assert jscpd.is_skipped("pkg/conftest.py")
    assert not jscpd.is_skipped("tools/x/x_core/main.py")


def test_write_config_uses_absolute_paths(tmp_path: Path) -> None:
    config = jscpd.write_config(tmp_path, ["a/b.py"], tmp_path / "out")
    data = json.loads(config.read_text(encoding="utf-8"))
    assert data["path"] == [str((tmp_path / "a/b.py").resolve())]
    assert Path(data["path"][0]).is_absolute()
    assert data["minTokens"] == jscpd.MIN_TOKENS
