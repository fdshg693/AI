"""Lint the plans that the staged ``plans/`` files belong to, in the umbrella and submodules.

A thin wrapper around ``plans/lint_plans.py --only`` (installed by skill-tools from
``templates/core/plans``; do not edit it here), called once per plan folder
(``plans.roots``). Only the committed plans are reported, so a plan another agent is still
writing does not block this commit. Deleted files count too: a plan that depends on a
deleted one is reported.

The linter reads the working tree, not the index, so a commit that stages only part of a
plan is judged by the unstaged content as well.

Wired into ``precommit check``. CI runs it with ``--all`` over every plan.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402
from plans.roots import LINTER, plan_root_of, plan_roots  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
OVERVIEW = "00-overview.md"


def plan_targets(staged: list[str], roots: list[str]) -> dict[str, list[str]]:
    """Plan folder -> paths for ``--only``: one per plan, to fit a Windows command line."""
    targets: dict[str, set[str]] = {}
    for rel in staged:
        plans = plan_root_of(rel, roots)
        if plans is None:
            continue
        inner = PurePosixPath(rel).relative_to(plans).parts
        target = rel if len(inner) == 1 else f"{plans}/{inner[0]}/{OVERVIEW}"
        targets.setdefault(plans, set()).add(target)
    return {plans: sorted(paths) for plans, paths in sorted(targets.items())}


def lint(root: Path, plans: str, targets: list[str] | None = None) -> int:
    """Lint one plan folder; only the plans of ``targets`` when given."""
    only = [] if targets is None else ["--only", *targets]
    result = subprocess.run(
        [sys.executable, "-X", "utf8", LINTER, plans, *only],
        cwd=root,
        env=repo_git.clean_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.stdout:
        print(f"[{plans}]\n{result.stdout}", end="")
    print(result.stderr, end="", file=sys.stderr)
    return result.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--all", action="store_true", help="lint every plan of every repository")
    args = parser.parse_args(argv)
    roots = plan_roots(REPO_ROOT)
    if args.all:
        codes = [lint(REPO_ROOT, plans) for plans in roots]
    else:
        try:
            staged = repo_git.scoped_staged_files(REPO_ROOT, include_deleted=True)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        codes = [lint(REPO_ROOT, *item) for item in plan_targets(staged, roots).items()]
    return 1 if any(codes) else 0


if __name__ == "__main__":
    sys.exit(main())
