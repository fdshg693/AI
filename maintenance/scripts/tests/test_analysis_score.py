from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import report, score  # noqa: E402
from analysis.churn import Churn  # noqa: E402
from analysis.collectors import size  # noqa: E402
from analysis.collectors.lizard import FunctionMetrics, write_functions  # noqa: E402
from analysis.findings import CollectorResult, Finding  # noqa: E402


def _fn(path: str, name: str, start: int, end: int, cognitive: int) -> FunctionMetrics:
    return FunctionMetrics(
        path, name, start, end, nloc=end - start, ccn=1, cognitive=cognitive, params=0
    )


FUNCTIONS = [
    _fn("a.py", "busy", 1, 20, 10),
    _fn("a.py", "calm", 30, 40, 2),
    _fn("b.py", "tangled", 1, 50, 40),
    _fn("c.py", "untouched", 1, 10, 5),
]
REVISIONS = Counter({"a.py": 10, "b.py": 2})
FINDINGS = [
    Finding("ruff", "C901", "a.py", 1, "complexity", "too complex", symbol="busy"),
    Finding("vulture", "unused-function", "a.py", 35, "unused", "unused", symbol="calm"),
    Finding("jscpd", "clone", "a.py", 5, "intentional-copy", "copy of skill"),
    Finding("knip", "exports", "b.py", None, "unused", "exports: x"),
]


def test_file_score_multiplies_normalised_churn_and_complexity() -> None:
    ranked = score.rank_files(FUNCTIONS, REVISIONS, FINDINGS)
    assert [(h.path, round(h.score, 3)) for h in ranked] == [
        ("a.py", 0.3),  # 10/10 x 12/40
        ("b.py", 0.2),  # 2/10 x 40/40
        ("c.py", 0.0),
    ]
    # intentional-copy is not evidence.
    assert ranked[0].evidence() == {"complexity": 1, "unused": 1}


def test_function_score_and_evidence_inside_its_lines() -> None:
    ranked = score.rank_functions(FUNCTIONS, REVISIONS, FINDINGS)
    assert [(h.function.name, h.score) for h in ranked] == [
        ("busy", 100),
        ("tangled", 80),
        ("calm", 20),
        ("untouched", 0),
    ]
    assert [f.rule for f in ranked[0].findings] == ["C901"]
    assert [f.rule for f in ranked[2].findings] == ["unused-function"]


def test_without_history_complexity_alone_ranks() -> None:
    files = score.rank_files(FUNCTIONS, Counter(), FINDINGS, use_churn=False)
    assert [h.path for h in files] == ["b.py", "a.py", "c.py"]
    functions = score.rank_functions(FUNCTIONS, Counter(), FINDINGS, use_churn=False)
    assert functions[0].function.name == "tangled"
    assert functions[0].score == 40


def test_report_from_output_directory(tmp_path: Path) -> None:
    write_functions(FUNCTIONS, tmp_path)
    CollectorResult("ruff", FINDINGS[:1]).write(tmp_path)
    CollectorResult("vulture", FINDINGS[1:2]).write(tmp_path)
    CollectorResult("jscpd", FINDINGS[2:3]).write(tmp_path)
    CollectorResult("knip", FINDINGS[3:]).write(tmp_path)
    CollectorResult("imports", error="RuntimeError: boom").write(tmp_path)
    churn = Churn(revisions=REVISIONS, commits=12, repos=["."], missing={})
    built = report.build(tmp_path, churn, generated="2026-12-17T00:00:00+09:00")
    md_path, json_path = report.write(built, tmp_path, top=5)

    md = md_path.read_text(encoding="utf-8")
    assert "collector `imports` failed: RuntimeError: boom" in md
    assert "| 1 | 0.300 | 10 | 12 | 2 | complexity 1, unused 1 | `a.py` |" in md
    assert "`a.py:1` busy" in md
    # intentional-copy is listed last.
    assert md.index("### unused") < md.index("### intentional-copy")

    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["scoring"] == "churn x cognitive"
    assert [f["path"] for f in data["files"]] == ["a.py", "b.py"]
    assert len(data["findings"]) == 4


def test_report_falls_back_without_history(tmp_path: Path) -> None:
    write_functions(FUNCTIONS, tmp_path)
    churn = Churn(repos=["."], missing={"tools": "shallow clone"})
    built = report.build(tmp_path, churn)
    notes = built.not_analysed()
    assert "history of `tools` unavailable (shallow clone)" in notes
    assert "no lizard result (functions.json): hotspots cannot be scored" in notes
    assert built.files[0].path == "b.py"


SIZES = size.Sizes(
    files=[
        size.FileSize("a.py", 600),
        size.FileSize("flat.ts", 900),  # no functions: lizard says nothing about it
        size.FileSize("b.py", 500),  # at the threshold, not over it
    ],
    classes=[size.ClassSize("c.py", "Big", 3, 300, 12), size.ClassSize("a.py", "Small", 1, 299, 1)],
)


def _write_sizes(out_dir: Path, sizes: size.Sizes) -> None:
    size.write_sizes(sizes, out_dir)
    CollectorResult("size", size.to_findings(sizes)).write(out_dir)


def _build(out_dir: Path) -> report.Report:
    return report.build(out_dir, Churn(revisions=REVISIONS, commits=12, repos=["."], missing={}))


def test_size_tables_join_complexity_churn_and_rank(tmp_path: Path) -> None:
    write_functions(FUNCTIONS, tmp_path)
    before = _build(tmp_path)
    _write_sizes(tmp_path, SIZES)
    built = _build(tmp_path)
    md = report.render_markdown(built)

    assert "## 大きいファイル（2）" in md
    flat = "| 900 |  |  |  | 0 |  | `flat.ts` |"
    assert md.index(flat) < md.index("| 600 | 2 | 12 | 10 | 10 | 1 | `a.py` |")
    assert "## 大きいクラス（1）" in md
    # c.py scores 0 and is not in the hotspot table, but still has a rank.
    assert "| 300 | 12 | 0 | 3 | `c.py:3` Big |" in md
    # Only the two tables list them, not the per-category section.
    assert "### size" not in md
    # Evidence, but not score: the ranking is the same as without sizes.
    assert built.files[0].evidence() == {"size": 1}
    assert [(h.path, h.score) for h in built.files] == [(h.path, h.score) for h in before.files]
    assert [(h.location, h.score) for h in built.functions] == [
        (h.location, h.score) for h in before.functions
    ]


def test_size_tables_ignore_category_and_follow_the_limit(tmp_path: Path) -> None:
    write_functions(FUNCTIONS, tmp_path)
    _write_sizes(tmp_path, SIZES)
    built = _build(tmp_path)
    md = report.render_markdown(built, categories=["unused"], category_limit=1)
    assert "`flat.ts` |" in md
    assert "| 600 |" not in md
    assert "…ほか 1 件" in md
    assert "の表に出す" in report.render_markdown(built, categories=["size"])
    # The JSON keeps every row.
    data = report.to_json(built, top=1, categories=["unused"])
    assert [row["path"] for row in data["large_files"]] == ["flat.ts", "a.py"]
    assert data["large_classes"][0]["methods"] == 12


def test_size_not_measured_is_not_zero(tmp_path: Path) -> None:
    write_functions(FUNCTIONS, tmp_path)
    note = "no size result (sizes.json): large files and classes were not measured"
    built = _build(tmp_path)
    assert note in built.not_analysed()
    assert "計測していない" in report.render_markdown(built)
    assert report.to_json(built)["large_files"] is None

    # A failed run must not show the sizes an earlier run left behind.
    _write_sizes(tmp_path, SIZES)
    CollectorResult("size", error="OSError: gone").write(tmp_path)
    assert note in _build(tmp_path).not_analysed()

    _write_sizes(tmp_path, size.Sizes([], []))
    built = _build(tmp_path)
    assert note not in built.not_analysed()
    assert "## 大きいファイル（0）" in report.render_markdown(built)
    assert report.to_json(built)["large_files"] == []
