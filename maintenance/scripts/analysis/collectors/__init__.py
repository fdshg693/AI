"""Collectors: one module per tool, each turning tool output into findings.

A collector is a callable ``(root, targets, out_dir) -> list[Finding]`` registered
in :data:`COLLECTORS`. It raises on failure; the entry point records the error
and moves on to the next collector.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from analysis.findings import Finding
from analysis.targets import Targets

Collector = Callable[[Path, Targets, Path], list[Finding]]


def _ruff(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import ruff

    return ruff.run(root, targets.python)


COLLECTORS: dict[str, Collector] = {
    "ruff": _ruff,
}
