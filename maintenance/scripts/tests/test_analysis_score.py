from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import report, score  # noqa: E402
from analysis.churn import Churn  # noqa: E402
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
    Finding("knip", "exports", "b.py", None, "unused", "x; check before removing"),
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
    assert "**要確認**" in md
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
