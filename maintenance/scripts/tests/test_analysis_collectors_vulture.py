from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import vulture  # noqa: E402


def item(filename: Path, name: str, typ: str = "function", confidence: int = 60):
    return SimpleNamespace(
        filename=filename,
        first_lineno=4,
        name=name,
        typ=typ,
        confidence=confidence,
        message=f"unused {typ} '{name}'",
    )


def test_to_findings_relativizes_and_drops_whitelist(tmp_path: Path) -> None:
    items = [
        item(tmp_path / "pkg" / "mod.py", "helper"),
        item(tmp_path / "wl" / "fixtures.py", "clean_tables", "variable", 100),
    ]
    findings = vulture.to_findings(items, tmp_path, skip={"wl/fixtures.py"})
    assert len(findings) == 1
    finding = findings[0]
    assert (finding.path, finding.line, finding.symbol, finding.rule) == (
        "pkg/mod.py",
        4,
        "helper",
        "unused-function",
    )
    assert (finding.category, finding.value) == ("unused", 60.0)
    assert "60% confidence" in finding.message


def test_whitelist_files_exist() -> None:
    names = [path.name for path in vulture.whitelist_files()]
    assert "pytest_fixtures.py" in names
