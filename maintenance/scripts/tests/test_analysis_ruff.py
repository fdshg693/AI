from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import ruff  # noqa: E402

COMPLEX = (
    "def tangled(a, b, c, d, e, f):\n"
    + "".join(f"    if a == {i}:\n        return {i}\n" for i in range(12))
    + "    return -1\n"
)


def test_parse_extracts_symbol_value_and_category(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg/mod.py").write_text("x = 1\n\ndef  handler(a):\n    pass\n", encoding="utf-8")
    output = json.dumps(
        [
            {
                "code": "C901",
                "message": "`main` is too complex (13 > 10)",
                "filename": str(tmp_path / "pkg/mod.py"),
                "location": {"row": 3, "column": 6},
            },
            {
                "code": "PLR0913",
                "message": "Too many arguments in function definition (7 > 5)",
                "filename": str(tmp_path / "pkg/mod.py"),
                "location": {"row": 3, "column": 6},
            },
            {
                "code": "B904",
                "message": "Within an `except` clause, raise exceptions with `raise ... from err`",
                "filename": str(tmp_path / "pkg/mod.py"),
                "location": {"row": 1, "column": 1},
            },
            {
                "code": None,
                "message": "SyntaxError: unexpected indent",
                "filename": str(tmp_path / "pkg/mod.py"),
                "location": {"row": 9, "column": 1},
            },
        ]
    )

    findings = ruff.parse(output, tmp_path)

    c901, plr, b904, syntax = findings
    assert (c901.path, c901.symbol, c901.value, c901.category) == (
        "pkg/mod.py",
        "main",
        13.0,
        "complexity",
    )
    assert (plr.symbol, plr.value, plr.category) == ("handler", 7.0, "complexity")
    assert (b904.symbol, b904.value, b904.category) == (None, None, "bug-risk")
    assert (syntax.rule, syntax.category, syntax.symbol) == ("syntax-error", "lint", None)


def test_category_for() -> None:
    assert ruff.category_for("C901") == "complexity"
    assert ruff.category_for("PLR0915") == "complexity"
    assert ruff.category_for("F401") == "unused"
    assert ruff.category_for("SIM105") == "simplification"
    assert ruff.category_for("PERF401") == "performance"
    assert ruff.category_for("E741") == "lint"


def test_chunks_respect_limit() -> None:
    paths = [f"dir/file{i:03}.py" for i in range(100)]
    batches = list(ruff.chunks(paths, limit=200))
    assert [path for batch in batches for path in batch] == paths
    assert all(sum(len(p) + 1 for p in batch) <= 200 for batch in batches)
    assert len(batches) > 1


def test_run_uses_analysis_profile(tmp_path: Path) -> None:
    (tmp_path / "complex.py").write_text(COMPLEX, encoding="utf-8")
    (tmp_path / "unused.py").write_text("import os\n", encoding="utf-8")

    findings = ruff.run(tmp_path, ["complex.py", "unused.py"])

    rules = {(f.rule, f.path, f.symbol) for f in findings}
    # Added by ruff-analysis.toml.
    assert ("C901", "complex.py", "tangled") in rules
    assert ("PLR0911", "complex.py", "tangled") in rules
    assert ("PLR0913", "complex.py", "tangled") in rules
    # Inherited from the root pyproject.toml through `extend`.
    assert ("F401", "unused.py", None) in rules
