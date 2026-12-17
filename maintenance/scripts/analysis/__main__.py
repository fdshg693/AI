"""Entry point: ``python -m analysis [--only NAME ...] [--out DIR]``.

Writes into the output directory (default ``<umbrella>/temp/static-analysis``):

- ``targets-python.txt`` / ``targets-ts.txt`` — umbrella-relative target lists
- ``targets.json`` — counts, analysed and skipped (not checked out) repositories
- ``collectors/<name>.json`` — one :class:`CollectorResult` per collector run

Collectors not selected with ``--only`` keep their previous file. A failing
collector is recorded with its error and does not stop the others.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

from analysis import targets as targets_mod
from analysis.collectors import COLLECTORS
from analysis.findings import CollectorResult

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUT = ROOT / "temp" / "static-analysis"


def run_collector(name: str, root: Path, targets, out_dir: Path) -> CollectorResult:
    started = time.perf_counter()
    try:
        findings = COLLECTORS[name](root, targets, out_dir)
    except Exception as exc:  # noqa: BLE001 - one broken tool must not stop the rest
        return CollectorResult(
            name=name,
            error=f"{type(exc).__name__}: {exc}",
            duration_s=time.perf_counter() - started,
        )
    return CollectorResult(name=name, findings=findings, duration_s=time.perf_counter() - started)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m analysis", description=__doc__.split("\n")[0])
    parser.add_argument(
        "--only",
        action="append",
        choices=sorted(COLLECTORS),
        help="run only this collector (repeatable); default: all",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="output directory")
    args = parser.parse_args(argv)

    out_dir = args.out.resolve()
    targets = targets_mod.collect(ROOT)
    targets_mod.write_lists(targets, out_dir)
    print(
        f"targets: {len(targets.python)} Python, {len(targets.ts)} TS/JS "
        f"({targets.excluded} excluded) in {len(targets.repos)} repositories"
    )
    if targets.skipped_repos:
        print(f"not checked out (skipped): {', '.join(targets.skipped_repos)}")

    failed = 0
    for name in args.only or sorted(COLLECTORS):
        result = run_collector(name, ROOT, targets, out_dir)
        path = result.write(out_dir)
        if result.error:
            failed += 1
            print(f"{name}: FAILED ({result.error})", file=sys.stderr)
            continue
        by_category = Counter(finding.category for finding in result.findings)
        detail = ", ".join(f"{cat} {count}" for cat, count in by_category.most_common())
        print(
            f"{name}: {len(result.findings)} findings in {result.duration_s:.1f}s"
            f"{f' ({detail})' if detail else ''} -> {path.relative_to(out_dir)}"
        )
    print(f"output: {out_dir}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
