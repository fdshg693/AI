"""Entry point: ``python -m analysis [--only NAME ...] [--report-only] [--since DATE] [--top N]``.

Writes into the output directory (default ``<umbrella>/temp/static-analysis``):

- ``targets-python.txt`` / ``targets-ts.txt`` — umbrella-relative target lists
- ``targets.json`` — counts, analysed and skipped (not checked out) repositories
- ``collectors/<name>.json`` — one :class:`CollectorResult` per collector run
- ``report.md`` / ``report.json`` — hotspots (churn x complexity) and findings
  per category (:mod:`analysis.report`), from every collector file present

Collectors not selected with ``--only`` keep their previous file. A failing
collector is recorded with its error and does not stop the others.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter
from pathlib import Path

from analysis import churn as churn_mod
from analysis import report as report_mod
from analysis import targets as targets_mod
from analysis.collectors import COLLECTORS
from analysis.findings import CATEGORIES, CollectorResult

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
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="skip the collectors; rebuild the report from the files already in --out",
    )
    parser.add_argument(
        "--since", help="count changes since this date (git --since, e.g. 2026-06-01); default: all"
    )
    parser.add_argument(
        "--top", type=int, default=20, help="hotspot rows per table (0 = all, default 20)"
    )
    parser.add_argument(
        "--category",
        action="append",
        choices=CATEGORIES,
        help="list only this category in the per-category section (repeatable); "
        "the hotspot and size tables are always shown",
    )
    parser.add_argument(
        "--category-limit",
        type=int,
        default=report_mod.DEFAULT_CATEGORY_LIMIT,
        help=f"findings per category and rows per size table in report.md (0 = all, default "
        f"{report_mod.DEFAULT_CATEGORY_LIMIT})",
    )
    args = parser.parse_args(argv)

    out_dir = args.out.resolve()
    failed = 0 if args.report_only else run_collectors(args.only, out_dir)
    write_report(args, out_dir)
    print(f"output: {out_dir}")
    return 1 if failed else 0


def write_report(args: argparse.Namespace, out_dir: Path) -> None:
    started = time.perf_counter()
    churn = churn_mod.collect(ROOT, since=args.since)
    report = report_mod.build(out_dir, churn)
    md, _ = report_mod.write(
        report,
        out_dir,
        top=args.top,
        categories=args.category,
        category_limit=args.category_limit,
    )
    summary = churn.summary()
    print(
        f"report: {summary['commits']} commits, {summary['files_changed']} files changed "
        f"in {time.perf_counter() - started:.1f}s -> {md.relative_to(out_dir)}"
    )
    for note in report.not_analysed():
        print(f"note: {note}", file=sys.stderr)


def run_collectors(only: list[str] | None, out_dir: Path) -> int:
    targets = targets_mod.collect(ROOT)
    targets_mod.write_lists(targets, out_dir)
    print(
        f"targets: {len(targets.python)} Python, {len(targets.ts)} TS/JS "
        f"({targets.excluded} excluded) in {len(targets.repos)} repositories"
    )
    if targets.skipped_repos:
        print(f"not checked out (skipped): {', '.join(targets.skipped_repos)}")

    failed = 0
    for name in only or sorted(COLLECTORS):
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
    return failed


if __name__ == "__main__":
    raise SystemExit(main())
