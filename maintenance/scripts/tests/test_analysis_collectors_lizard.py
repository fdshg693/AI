from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import lizard  # noqa: E402

CSV = (
    '5,5,41,1,5,"small@32-36@pkg/a.py","pkg/a.py","small","small( event )",32,36,3\n'
    "warning: something odd\n"
    '80,40,600,3,95,"big@10-104@pkg/b.py","pkg/b.py","Cls::big","Cls::big( self, a, b )",10,104,22\n'
    '12,9,90,2,14,"(anonymous)@7-20@./web/x.ts","./web/x.ts","(anonymous)","(anonymous)( a, b )",7,20,16\n'
)


def test_parse_reads_every_function_and_skips_noise() -> None:
    functions = lizard.parse(CSV)
    assert [(f.path, f.name, f.start, f.cognitive) for f in functions] == [
        ("pkg/a.py", "small", 32, 3),
        ("pkg/b.py", "Cls::big", 10, 22),
        ("web/x.ts", "(anonymous)", 7, 16),
    ]
    assert (functions[1].ccn, functions[1].nloc, functions[1].params) == (40, 80, 3)


def test_findings_only_above_threshold() -> None:
    findings = lizard.to_findings(lizard.parse(CSV))
    assert [(f.path, f.line, f.symbol, f.value) for f in findings] == [
        ("pkg/b.py", 10, "Cls::big", 22.0),
        ("web/x.ts", 7, "(anonymous)", 16.0),
    ]
    assert {f.category for f in findings} == {"complexity"}


def test_functions_round_trip(tmp_path: Path) -> None:
    functions = lizard.parse(CSV)
    lizard.write_functions(functions, tmp_path)
    assert lizard.load_functions(tmp_path) == functions
    assert lizard.load_functions(tmp_path / "missing") == []
