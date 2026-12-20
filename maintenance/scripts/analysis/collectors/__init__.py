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


def _lizard(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import lizard

    return lizard.run(root, [*targets.python, *targets.ts], out_dir)


def _size(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import size

    return size.run(root, targets.python, targets.ts, out_dir)


def _vulture(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import vulture

    return vulture.run(root, targets.python)


def _jscpd(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import jscpd

    return jscpd.run(root, [*targets.python, *targets.ts], out_dir)


def _imports(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import imports

    return imports.run(root)


def _knip(root: Path, targets: Targets, out_dir: Path) -> list[Finding]:
    from analysis.collectors import knip

    return knip.run(root)


COLLECTORS: dict[str, Collector] = {
    "imports": _imports,
    "jscpd": _jscpd,
    "knip": _knip,
    "lizard": _lizard,
    "ruff": _ruff,
    "size": _size,
    "vulture": _vulture,
}
