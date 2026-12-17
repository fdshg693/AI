from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import model_refresh_report as mrr  # noqa: E402

TODAY = dt.date(2026, 12, 20)

SSOT = {
    "reviewed_at": dt.date(2026, 12, 17),
    "review_interval_days": 31,
    "roles": {"simple": {"min_intelligence": 35}, "daily": {"min_intelligence": 45}},
    "models": [
        {
            "name": "flash",
            "roles": ["simple"],
            "openrouter": "deepseek/flash-1",
            "evaluated": {
                "intelligence": 41,
                "input": 0.034,
                "output": 0.46,
                "pareto": ["input", "output"],
            },
            "surfaces": [
                {
                    "core": "openrouter",
                    "id": "deepseek/flash-1",
                    "verified_at": dt.date(2026, 12, 17),
                }
            ],
        },
        {
            "name": "claude-sonnet-5-5",
            "roles": ["daily"],
            "openrouter": "anthropic/claude-sonnet-5.5",
            "evaluated": {
                "intelligence": 55,
                "input": 2.0,
                "output": 10,
                "pareto": ["input", "output"],
            },
            "surfaces": [{"core": "claude", "id": "sonnet"}],
        },
    ],
}

# compare --json rows: (id, index, price)
PROMPT = [
    ("qwen/tiny-1", 25, 0.02),
    ("deepseek/flash-1", 41, 0.034),
    ("anthropic/claude-sonnet-5.5", 55, 2.0),
]
COMPLETION = [
    ("qwen/tiny-1", 25, 0.14),
    ("deepseek/flash-1", 41, 0.46),
    ("anthropic/claude-sonnet-5.5", 55, 10),
]
CATALOG = [
    "qwen/tiny-1",
    "deepseek/flash-1",
    "anthropic/claude-sonnet-5.5",
    "anthropic/claude-sonnet-5",
]


def rows(items: list[tuple[str, float, float]]) -> list[dict]:
    return [{"id": i, "name": i, "index": x, "price": p} for i, x, p in items]


def snap(prompt=PROMPT, completion=COMPLETION, catalog=CATALOG) -> mrr.Snapshot:
    return mrr.Snapshot(
        mrr._front(rows(prompt)),
        mrr._front(rows(completion)),
        mrr._catalog([{"id": i} for i in catalog]),
    )


def test_unchanged_front_needs_no_issue() -> None:
    report = mrr.build_report(SSOT, snap(), TODAY)
    assert report.issue_reasons == []
    sections = dict(report.sections)
    assert sections["Changes of adopted models (report only)"] == []
    assert sections["New models on the Pareto front (report only)"] == [
        "`qwen/tiny-1` (qwen/tiny-1): index 25, on the input/output front"
    ]


def test_cheaper_model_meeting_floor_raises_issue() -> None:
    prompt = [*PROMPT[:2], ("moonshotai/kimi-9", 47, 0.2), PROMPT[2]]
    report = mrr.build_report(SSOT, snap(prompt=prompt), TODAY)
    assert len(report.issue_reasons) == 1
    assert "Role `daily`" in report.issue_reasons[0]
    assert "`moonshotai/kimi-9`" in report.issue_reasons[0]


def test_output_axis_candidate_is_report_only() -> None:
    completion = [*COMPLETION[:2], ("minimax/m4", 47, 3.1), COMPLETION[2]]
    report = mrr.build_report(SSOT, snap(completion=completion), TODAY)
    assert report.issue_reasons == []
    lines = dict(report.sections)["Cheapest model per role"]
    assert (
        "`daily` (floor 45, output price): `minimax/m4` index 47, $3.1/M — **not adopted**" in lines
    )


def test_missing_model_raises_issue() -> None:
    report = mrr.build_report(SSOT, snap(catalog=CATALOG[:2]), TODAY)
    assert any("no longer in the OpenRouter catalog" in r for r in report.issue_reasons)


def test_newer_anthropic_generation_raises_issue() -> None:
    catalog = [*CATALOG, "anthropic/claude-sonnet-6", "anthropic/claude-opus-9"]
    reasons = mrr.newer_anthropic(SSOT, snap(catalog=catalog))
    # opus is not an adopted family here, and sonnet-5 is older.
    assert len(reasons) == 1
    assert reasons[0].startswith("`anthropic/claude-sonnet-6`")


def test_small_price_change_is_ignored_large_one_reported() -> None:
    prompt = [PROMPT[0], ("deepseek/flash-1", 41, 0.035), ("anthropic/claude-sonnet-5.5", 56, 3.0)]
    lines = mrr.drift(SSOT, snap(prompt=prompt))
    assert lines == [
        "`claude-sonnet-5-5`: intelligence 55 → 56",
        "`claude-sonnet-5-5`: input price $2 → $3/M",
    ]


def test_overdue_review_and_surfaces() -> None:
    later = dt.date(2027, 2, 1)
    report = mrr.build_report(SSOT, snap(), later)
    assert report.issue_reasons == ["`reviewed_at` (2026-12-17) is older than 31 days"]
    assert dict(report.sections)["Overdue surface verification (confirm by hand)"] == [
        "`flash` / openrouter `deepseek/flash-1`: verified_at 2026-12-17"
    ]
    assert "confirm them by hand" in mrr.render(report, SSOT, later)


def test_main_from_json(tmp_path: Path) -> None:
    config = tmp_path / "models.yaml"
    config.write_text(json.dumps(SSOT, default=str), encoding="utf-8")
    files = []
    for name, data in (
        ("prompt", rows(PROMPT)),
        ("completion", rows(COMPLETION)),
        ("catalog", [{"id": i} for i in CATALOG[:2]]),
    ):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        files.append(str(path))
    out, gh = tmp_path / "report.md", tmp_path / "gh.txt"
    code = mrr.main(
        [
            "--config",
            str(config),
            "--from-json",
            *files,
            "--output",
            str(out),
            "--github-output",
            str(gh),
            "--today",
            "2026-12-20",
        ]
    )
    assert code == 0
    assert gh.read_text(encoding="utf-8") == "needs_issue=true\n"
    assert "no longer in the OpenRouter catalog" in out.read_text(encoding="utf-8")


def test_adopted_model_off_the_front_is_report_only() -> None:
    report = mrr.build_report(SSOT, snap(prompt=PROMPT[:2]), TODAY)
    assert report.issue_reasons == []
    assert mrr.drift(SSOT, snap(prompt=PROMPT[:2])) == [
        "`claude-sonnet-5-5`: Pareto axes ['input', 'output'] → ['output']"
    ]
