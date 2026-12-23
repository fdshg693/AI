from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import check_model_refs as cmr  # noqa: E402
from check.check_model_refs import Allow, Config, Retired  # noqa: E402

CONFIG = Config(
    known=frozenset(
        {
            "claude-sonnet-5-5",
            "claude-sonnet-5.5",
            "anthropic/claude-sonnet-5.5",
            "cline-pass/kimi-k3.1-pro",
            "composer-2.5",
            "gpt-6.1-terra",
        }
    ),
    retired=(
        Retired("claude-sonnet-5", "claude-sonnet-5-5"),
        Retired("claude-haiku-4-5*", "claude-haiku-5-5"),
        Retired("gpt-5.6-luna", "gpt-6.1-terra"),
    ),
    allow=(Allow("**/tests/**", ()), Allow("docs/history.md", ("claude-sonnet-5",))),
    reviewed_at=dt.date(2026, 12, 1),
    review_interval_days=31,
    surfaces_verified=(("claude-sonnet-5-5", "claude-sonnet-5-5", dt.date(2026, 10, 1)),),
)


def ids(text: str) -> list[str]:
    return [model_id for _, model_id in cmr.find_ids(text)]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("model = 'claude-sonnet-5-5'", ["claude-sonnet-5-5"]),
        ("copilot: claude-sonnet-5.5.", ["claude-sonnet-5.5"]),
        ("use openai/gpt-5.6-luna:nitro here", ["openai/gpt-5.6-luna:nitro"]),
        ("cline-pass/kimi-k3.1-pro and composer-2.5", ["cline-pass/kimi-k3.1-pro", "composer-2.5"]),
        (
            "gemini-4-neon, grok-4.7-medium, o4-mini",
            ["gemini-4-neon", "grok-4.7-medium", "o4-mini"],
        ),
        ("z-ai/glm-5.3-flash", ["z-ai/glm-5.3-flash"]),
        ("id = 'gemini-helium'", ["gemini-helium"]),
        ("google/gemini-helium:nitro", ["google/gemini-helium:nitro"]),
        ("gemini-helium-low.", ["gemini-helium-low"]),
        (
            "claude-3-7-sonnet-20250219 or claude-3.5-sonnet",
            ["claude-3-7-sonnet-20250219", "claude-3.5-sonnet"],
        ),
        ("anthropic/claude-3-5-sonnet", ["anthropic/claude-3-5-sonnet"]),
    ],
)
def test_find_ids(text: str, expected: list[str]) -> None:
    assert ids(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "uses: openai/codex-action@v1",
        "https://example.com/google/docs/page",
        "openai/v1/chat",
        "--model sonnet  # alias",
        "path/to/claude-sonnet-5-5.md",
        "my-gpt-5-wrapper",
        "gemini-cli, gemini-api and gemini-heliumx",
        "google/gemini-cli",
    ],
)
def test_find_ids_ignores_paths_and_aliases(text: str) -> None:
    assert ids(text) == []


def check(files: dict[str, str], **kwargs: bool) -> cmr.Report:
    return cmr.check_files(CONFIG, files, files.get, **kwargs)


def test_retired_is_exact_not_prefix() -> None:
    report = check({"a.toml": "m = 'claude-sonnet-5'\nn = 'claude-sonnet-5-5'\n"})
    assert report.errors == ["a.toml:1: claude-sonnet-5 is retired; use claude-sonnet-5-5"]
    assert report.warnings == []


def test_retired_matches_openrouter_and_variant_and_glob() -> None:
    report = check({"a.md": "openai/gpt-5.6-luna:nitro\nclaude-haiku-4-5-20251001\n"})
    assert [e.split(": ", 1)[1] for e in report.errors] == [
        "openai/gpt-5.6-luna:nitro is retired; use gpt-6.1-terra",
        "claude-haiku-4-5-20251001 is retired; use claude-haiku-5-5",
    ]


def test_unknown_ids_are_grouped_warnings() -> None:
    report = check({"a.md": "gpt-4o\n", "b.md": "gpt-4o gpt-4o\n", "c.md": "gpt-4o\ngpt-4o\n"})
    assert report.errors == []
    assert report.warnings == [
        "gpt-4o: not in registry/models.yaml (5 refs: a.md:1, b.md:1, b.md:1, +2 more)"
    ]


def test_allow_and_excluded_paths() -> None:
    report = check(
        {
            "tools/x/tests/test_a.py": "claude-sonnet-5 gpt-4o",
            "docs/history.md": "claude-sonnet-5 gpt-5.6-luna",
            "skills/plugins/p/skills/s/output/page.md": "claude-sonnet-5",
            "pnpm-lock.yaml": "gpt-5.6-luna",
            ".github/workflows/x.lock.yml": "gpt-5.6-luna",
        }
    )
    assert report.errors == ["docs/history.md:1: gpt-5.6-luna is retired; use gpt-6.1-terra"]


def test_retired_only_skips_unknown() -> None:
    report = check({"a.md": "gpt-4o claude-sonnet-5"}, retired_only=True)
    assert len(report.errors) == 1
    assert report.warnings == []


def test_ssot_warnings_for_expiry_and_stale_allow() -> None:
    warnings = cmr.ssot_warnings(CONFIG, dt.date(2027, 1, 15), ["tools/x/tests/test_a.py"])
    assert any("reviewed_at 2026-12-01 is older than 31 days" in w for w in warnings)
    assert any("surface claude-sonnet-5-5 verified_at 2026-10-01" in w for w in warnings)
    assert any("allow docs/history.md matches no tracked file" in w for w in warnings)
    assert not any("allow **/tests/**" in w for w in warnings)


def test_ssot_warnings_none_when_fresh() -> None:
    fresh = Config(**{**CONFIG.__dict__, "surfaces_verified": ()})
    assert (
        cmr.ssot_warnings(fresh, dt.date(2026, 12, 17), ["a/tests/t.py", "docs/history.md"]) == []
    )


def test_load_config_floors_and_validation(tmp_path: Path) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(
        """
reviewed_at: 2026-12-17
review_interval_days: 31
roles:
  daily: { min_intelligence: 45 }
models:
  - name: low
    roles: [daily]
    openrouter: x/low-1
    evaluated: { intelligence: 40 }
    surfaces:
      - { core: openrouter, id: x/low-1, verified_at: 2026-12-17, how: catalog }
  - name: excused
    roles: [daily]
    exception: Cursor's own model.
    surfaces:
      - { core: cursor, id: excused-1, how: not run }
retired:
  - { pattern: old-1, successor: low, reason: replaced }
allow:
  - { path: "**/tests/**", reason: dummies }
""",
        encoding="utf-8",
    )
    config = cmr.load_config(path)
    assert {"low", "x/low-1", "excused", "excused-1"} <= config.known
    assert config.surfaces_verified == (("low", "x/low-1", dt.date(2026, 12, 17)),)
    assert config.floor_warnings == (
        "low: intelligence 40 is below the daily floor 45 (add an exception with the reason, or drop the role)",
    )

    path.write_text("reviewed_at: 2026-12-17\nallow:\n  - { path: a }\n", encoding="utf-8")
    with pytest.raises(ValueError, match="reason is required"):
        cmr.load_config(path)


def test_real_ssot_loads_without_floor_warnings() -> None:
    config = cmr.load_config()
    assert config.floor_warnings == ()
    assert "claude-sonnet-5-6" in config.known
