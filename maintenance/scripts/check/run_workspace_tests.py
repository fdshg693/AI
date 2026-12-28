"""Run pytest for every uv workspace member, one member at a time.

Reads ``[tool.uv.workspace].members`` from the root ``pyproject.toml`` and runs
``uv run pytest`` inside each member directory, then inside ``EXTRA_DIRS``
(``maintenance/scripts`` and the packages outside the workspace). A single ``pytest`` over the whole tree does not work:
members keep ``tests/`` without ``__init__.py``, and identically named
``conftest.py`` files (e.g. ``mcps/dynamic_prompt`` and ``mcps/memo``) collide.

``--workers N`` runs the tests of a member in N processes if the member depends
on ``pytest-xdist``. ``--skip-separate-jobs`` leaves out the members that CI
tests in a job of their own (``check.ci_budget``).

A member with no tests (pytest exit code 5) counts as passing. The exit code is
1 when any member fails.

A member that takes longer than its limit in ``check.ci_budget``, or whose exception
is past its review date, gets a warning; the exit code does not change. In GitHub
Actions the warnings are annotations, and the job summary gets a table of the times.

Used by the ``workspace-tests`` and ``auto-refactor-tests`` jobs in ``.github/workflows/umbrella-check.yml``
(Ubuntu) to catch tests that only fail on Linux; run manually with
``just --justfile maintenance/scripts/justfile workspace-test``.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path

from check.ci_budget import LIMIT_EXCEPTIONS, SEPARATE_JOB_MEMBERS, limit_for

REPO_ROOT = Path(__file__).resolve().parents[3]
# Packages in the workspace's `exclude`. A plain `uv run` there would create a lock file and a
# .venv of its own, so their tests run with the dependencies their pyproject.toml lists.
STANDALONE_DIRS = ("agent-compat/hooks/agent-hook-kit", "workflow/claude-docker")
EXTRA_DIRS = ("maintenance/scripts", *STANDALONE_DIRS)
NO_TESTS_COLLECTED = 5
POLICY_DOC = "maintenance/docs/ci-policy.md"

# Reads back what ``Result.line`` writes. Past CI logs are read with it too, where a
# timestamp precedes the line, so do not change the format.
RESULT_LINE = re.compile(
    r"(?:^|\s)(?P<member>[^\s:]+): (?:ok|FAILED \(exit (?P<code>-?\d+)\)) in (?P<seconds>\d+)s$"
)


@dataclass(frozen=True)
class Result:
    member: str
    code: int  # 0 when the member passed
    seconds: int

    @property
    def status(self) -> str:
        return f"FAILED (exit {self.code})" if self.code else "ok"

    @property
    def over_limit(self) -> bool:
        return self.seconds > limit_for(self.member)

    def line(self) -> str:
        return f"{self.member}: {self.status} in {self.seconds}s"


def parse_line(line: str) -> Result | None:
    match = RESULT_LINE.search(line.rstrip())
    if match is None:
        return None
    return Result(match["member"], int(match["code"] or 0), int(match["seconds"]))


def result_warnings(result: Result, today: dt.date) -> list[str]:
    warnings = []
    if result.over_limit:
        warnings.append(
            f"{result.member}: tests took {result.seconds}s, over the limit of "
            f"{limit_for(result.member)}s. See {POLICY_DOC}"
        )
    exception = LIMIT_EXCEPTIONS.get(result.member)
    if exception and today > exception.review_by:
        warnings.append(
            f"{result.member}: the exception to the time limit was due for review by "
            f"{exception.review_by}. See {POLICY_DOC}"
        )
    return warnings


def print_warning(message: str) -> None:
    prefix = "::warning::" if os.environ.get("GITHUB_ACTIONS") == "true" else "warning: "
    print(f"{prefix}{message}", flush=True)


def summary_table(results: list[Result]) -> str:
    rows = [
        f"| {r.member} | {r.status} | {r.seconds}s | {limit_for(r.member)}s "
        f"| {'⚠️ over' if r.over_limit else ''} |"
        for r in sorted(results, key=lambda r: r.seconds, reverse=True)
    ]
    return "\n".join(
        [
            "### Test time per workspace member",
            "",
            "| Member | Result | Time | Limit | |",
            "| --- | --- | ---: | ---: | --- |",
            *rows,
            "",
            f"What to do when a member is over its limit: `{POLICY_DOC}`",
            "",
        ]
    )


def write_summary(results: list[Result], warnings: list[str]) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path or not results:
        return
    text = summary_table(results)
    if warnings:
        text += "\n" + "\n".join(f"- ⚠️ {warning}" for warning in warnings) + "\n"
    with open(path, "a", encoding="utf-8") as file:
        file.write(text)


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


def standalone_options(directory: Path) -> list[str]:
    """Options for ``uv run`` that install a package with its extras and its dev group."""
    data = tomllib.loads((directory / "pyproject.toml").read_text(encoding="utf-8"))
    extras = ",".join(data["project"].get("optional-dependencies", {}))
    package = f"{directory}[{extras}]" if extras else str(directory)
    options = ["--no-project", "--python", "3.13", "--with-editable", package]
    for dependency in data.get("dependency-groups", {}).get("dev", []):
        options += ["--with", dependency]
    return options


def pytest_command(directory: Path, workers: int | None, *, standalone: bool = False) -> list[str]:
    options = standalone_options(directory) if standalone else []
    command = ["uv", "run", *options, "pytest", "-q", "-p", "no:cacheprovider"]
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
    results: list[Result] = []
    warnings: list[str] = []
    today = dt.date.today()
    for rel in targets:
        directory = REPO_ROOT / rel
        if not directory.is_dir():
            print(f"::error::{rel}: directory not found (submodule not checked out?)")
            failed.append(rel)
            continue
        print(f"::group::{rel}", flush=True)
        start = time.monotonic()
        command = pytest_command(directory, args.workers, standalone=rel in STANDALONE_DIRS)
        code = subprocess.run(command, cwd=directory).returncode
        print("::endgroup::", flush=True)
        elapsed = round(time.monotonic() - start)
        result = Result(rel, 0 if code == NO_TESTS_COLLECTED else code, elapsed)
        print(result.line(), flush=True)
        # After ::endgroup::, because a collapsed group hides what is inside it.
        for warning in result_warnings(result, today):
            print_warning(warning)
            warnings.append(warning)
        results.append(result)
        if result.code:
            failed.append(rel)

    write_summary(results, warnings)

    if failed:
        print(f"\n{len(failed)} member(s) failed: {', '.join(failed)}")
        return 1
    print(f"\nAll {len(targets)} member(s) passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
