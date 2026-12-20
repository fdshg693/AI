"""Common finding format shared by every collector.

A collector turns one tool's output into :class:`Finding` records and returns
them in a :class:`CollectorResult`. The entry point writes each result to
``<out>/collectors/<name>.json``; the hotspot report (Step5) reads those files
and ranks findings across tools. Paths are umbrella-relative and ``/``-separated.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# Categories the report groups by. A collector picks the closest one per rule.
CATEGORIES = (
    "complexity",  # function too complex / too long / too many branches or args
    "size",  # file or class long enough to check for mixed responsibilities
    "unused",  # dead code, unused imports/exports/files
    "duplication",  # copy-paste clones
    "intentional-copy",  # clones between self-contained units (skills), likely on purpose
    "dependency",  # import cycles, layering problems
    "bug-risk",  # likely bugs (bugbear etc.)
    "simplification",  # code that can be written more simply
    "performance",  # avoidable slow patterns
    "lint",  # anything else
)


@dataclass(frozen=True)
class Finding:
    tool: str
    rule: str
    path: str
    line: int | None
    category: str
    message: str
    symbol: str | None = None
    # The measured number when the rule has one (complexity, argument count, ...).
    value: float | None = None

    def __post_init__(self) -> None:
        if self.category not in CATEGORIES:
            raise ValueError(f"unknown category: {self.category}")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Finding:
        return cls(**{key: data.get(key) for key in cls.__dataclass_fields__})


@dataclass
class CollectorResult:
    name: str
    findings: list[Finding] = field(default_factory=list)
    # Set when the collector could not run (tool missing, crash); findings is then empty.
    error: str | None = None
    duration_s: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "error": self.error,
            "duration_s": round(self.duration_s, 3),
            "count": len(self.findings),
            "findings": [finding.to_dict() for finding in self.findings],
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CollectorResult:
        return cls(
            name=data["name"],
            findings=[Finding.from_dict(item) for item in data.get("findings", [])],
            error=data.get("error"),
            duration_s=data.get("duration_s", 0.0),
        )

    def write(self, out_dir: Path) -> Path:
        path = out_dir / "collectors" / f"{self.name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return path


def load_results(out_dir: Path) -> list[CollectorResult]:
    """Every ``<out>/collectors/*.json`` written by earlier runs, sorted by name."""
    directory = out_dir / "collectors"
    if not directory.is_dir():
        return []
    return [
        CollectorResult.from_dict(json.loads(path.read_text(encoding="utf-8")))
        for path in sorted(directory.glob("*.json"))
    ]
