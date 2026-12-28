"""List the unfinished plans of the umbrella and every checked-out submodule.

Reads the working tree. A plan is what ``plans/lint_plans.py`` checks: a folder with
``00-overview.md``, or a single Markdown file. Finished plans (``implementing-done``) are
left out; a plan whose frontmatter cannot be read is listed as such, never skipped.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import astuple, dataclass
from pathlib import Path
from types import ModuleType

import repo_git
from plans.roots import LINTER, plan_roots

REPO_ROOT = Path(__file__).resolve().parents[3]
DONE = "implementing-done"
UNREADABLE = "読めない"
HEADER = ("リポジトリ", "プラン", "status", "今のステップ", "paused")


@dataclass(frozen=True)
class Row:
    repo: str
    name: str
    status: str
    step: str = "-"
    paused: str = "-"


def load_linter(root: Path) -> ModuleType:
    """``plans/lint_plans.py``, so that the list reads frontmatter exactly as the lint does."""
    spec = importlib.util.spec_from_file_location("lint_plans", root / LINTER)
    if spec is None or spec.loader is None:
        raise ImportError(root / LINTER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan_files(plans: Path, linter: ModuleType) -> list[tuple[str, Path]]:
    """(plan name, file with its frontmatter), selected like ``Linter.run``."""
    found: list[tuple[str, Path]] = []
    for entry in sorted(plans.iterdir()):
        if entry.is_dir():
            overview = entry / linter.OVERVIEW
            if entry.name not in linter.SKIP_DIRS and overview.is_file():
                found.append((entry.name, overview))
        elif entry.suffix == ".md" and entry.name.lower() not in linter.SKIP_FILES:
            found.append((entry.name, entry))
    return found


def current_step(steps: dict[str, str]) -> str:
    """The first step under way, else the first one not started."""
    for states in (("in-progress", "paused"), ("todo",)):
        for name, state in steps.items():
            if state in states:
                return f"{name} ({state})"
    return "-"


def read_row(repo: str, name: str, path: Path, parse: Callable) -> Row:
    try:
        fm = parse(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        fm = None
    if fm is None or not fm.text("status"):
        return Row(repo, name, UNREADABLE)
    paused = [step for step, state in fm.steps.items() if state == "paused"]
    return Row(repo, name, fm.text("status"), current_step(fm.steps), ", ".join(paused) or "-")


def collect(root: Path, linter: ModuleType) -> list[Row]:
    rows: list[Row] = []
    for plans in plan_roots(root):
        repo = Path(plans).parent.as_posix()
        label = "umbrella" if repo == repo_git.UMBRELLA else repo
        for name, path in plan_files(root / plans, linter):
            row = read_row(label, name, path, linter.parse_frontmatter)
            if row.status != DONE:
                rows.append(row)
    return rows


def width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def table(rows: list[Row]) -> str:
    lines = [HEADER, *(astuple(row) for row in rows)]
    widths = [max(width(line[i]) for line in lines) for i in range(len(HEADER))]
    return "\n".join(
        "  ".join(cell + " " * (w - width(cell)) for cell, w in zip(line, widths)).rstrip()
        for line in lines
    )


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    rows = collect(REPO_ROOT, load_linter(REPO_ROOT))
    print(table(rows) if rows else "未完了のプランは無い")
    return 0


if __name__ == "__main__":
    sys.exit(main())
