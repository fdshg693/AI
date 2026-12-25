"""Run pytest for every uv workspace member, one member at a time.

Reads ``[tool.uv.workspace].members`` from the root ``pyproject.toml`` and runs
``uv run pytest`` inside each member directory, then inside
``maintenance/scripts``. A single ``pytest`` over the whole tree does not work:
members keep ``tests/`` without ``__init__.py``, and identically named
``conftest.py`` files (e.g. ``mcps/dynamic_prompt`` and ``mcps/memo``) collide.

``--workers N`` runs the tests of a member in N processes if the member depends
on ``pytest-xdist``. ``--skip-separate-jobs`` leaves out the members that CI
tests in a job of their own (``check.ci_budget``).

A member with no tests (pytest exit code 5) counts as passing. The exit code is
1 when any member fails.

Used by the ``workspace-tests`` and ``auto-refactor-tests`` jobs in ``.github/workflows/umbrella-check.yml``
(Ubuntu) to catch tests that only fail on Linux; run manually with
``just --justfile maintenance/scripts/justfile workspace-test``.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
import tomllib
from pathlib import Path

from check.ci_budget import SEPARATE_JOB_MEMBERS

REPO_ROOT = Path(__file__).resolve().parents[3]
EXTRA_DIRS = ("maintenance/scripts",)
NO_TESTS_COLLECTED = 5


def workspace_members(root: Path = REPO_ROOT) -> list[str]:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return list(data["tool"]["uv"]["workspace"]["members"])


def select_targets(paths: list[str], skip_separate_jobs: bool, root: Path = REPO_ROOT) -> list[str]:
    if paths:
        return paths
    targets = [*workspace_members(root), *EXTRA_DIRS]
    if skip_separate_jobs:
        targets = [rel for rel in targets if rel not in SEPARATE_JOB_MEMBERS]
    return targets


def has_xdist(directory: Path) -> bool:
    data = tomllib.loads((directory / "pyproject.toml").read_text(encoding="utf-8"))
    return any(
        isinstance(dep, str) and dep.startswith("pytest-xdist")
        for group in data.get("dependency-groups", {}).values()
        for dep in group
    )


def pytest_command(directory: Path, workers: int | None) -> list[str]:
    command = ["uv", "run", "pytest", "-q", "-p", "no:cacheprovider"]
    if workers and has_xdist(directory):
        command += ["-n", str(workers), "--dist", "worksteal"]
    return command


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "paths",
        nargs="*",
        help="Member directories to test (relative to the repo root). Default: all.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        metavar="N",
        help="Run each member that depends on pytest-xdist in N processes. Default: one process.",
    )
    parser.add_argument(
        "--skip-separate-jobs",
        action="store_true",
        help="Leave out the members that CI tests in a job of their own.",
    )
    args = parser.parse_args(argv)
    if args.paths and args.skip_separate_jobs:
        parser.error("--skip-separate-jobs cannot be combined with paths")

    targets = select_targets(args.paths, args.skip_separate_jobs)
    failed: list[str] = []
    for rel in targets:
        directory = REPO_ROOT / rel
        if not directory.is_dir():
            print(f"::error::{rel}: directory not found (submodule not checked out?)")
            failed.append(rel)
            continue
        print(f"::group::{rel}", flush=True)
        start = time.monotonic()
        code = subprocess.run(pytest_command(directory, args.workers), cwd=directory).returncode
        print("::endgroup::", flush=True)
        elapsed = time.monotonic() - start
        ok = code in (0, NO_TESTS_COLLECTED)
        status = "ok" if ok else f"FAILED (exit {code})"
        print(f"{rel}: {status} in {elapsed:.0f}s", flush=True)
        if not ok:
            failed.append(rel)

    if failed:
        print(f"\n{len(failed)} member(s) failed: {', '.join(failed)}")
        return 1
    print(f"\nAll {len(targets)} member(s) passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
