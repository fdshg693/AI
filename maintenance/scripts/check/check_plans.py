"""Lint the plans that the staged ``plans/`` files belong to.

A thin wrapper around ``plans/lint_plans.py --only`` (installed by skill-tools from
``templates/core/plans``; do not edit it here). Only the committed plans are reported, so
a plan another agent is still writing does not block this commit. Deleted files count
too: a plan that depends on a deleted one is reported.

The linter reads the working tree, not the index, so a commit that stages only part of a
plan is judged by the unstaged content as well.

Wired into ``precommit check``. CI runs ``plans/lint_plans.py plans`` over every plan.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
PLANS = "plans"
LINTER = f"{PLANS}/lint_plans.py"
OVERVIEW = "00-overview.md"


def plan_targets(staged: list[str]) -> list[str]:
    """Paths for ``--only``: one per plan, so a large commit fits in a Windows command line."""
    targets: set[str] = set()
    for rel in staged:
        parts = PurePosixPath(rel).parts
        if len(parts) < 2 or parts[0] != PLANS:
            continue
        targets.add(rel if len(parts) == 2 else f"{PLANS}/{parts[1]}/{OVERVIEW}")
    return sorted(targets)


def lint(root: Path, targets: list[str]) -> int:
    result = subprocess.run(
        [sys.executable, "-X", "utf8", LINTER, PLANS, "--only", *targets],
        cwd=root,
        env=repo_git.clean_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    return result.returncode


def main(argv: list[str] | None = None) -> int:
    del argv
    try:
        staged = repo_git.scoped_staged_files(REPO_ROOT, include_deleted=True)
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    targets = plan_targets(staged)
    return lint(REPO_ROOT, targets) if targets else 0


if __name__ == "__main__":
    sys.exit(main())
