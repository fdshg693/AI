"""List the unfinished plans of the umbrella and every checked-out submodule.

Reads the working tree. A plan is what ``plans/lint_plans.py`` checks: a folder with
``00-overview.md``, or a single Markdown file. Finished plans (``implementing-done``) are
left out; a plan whose frontmatter cannot be read is listed as such, never skipped.

``--locks`` also asks the remote of each repository who is working on the plans
(``plans/plan_lock.py``). A remote that cannot be read is a warning; the list still appears.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
import unicodedata
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import astuple, dataclass, replace
from pathlib import Path
from types import ModuleType

import repo_git
from plans.roots import LINTER, LOCKER, PLANS, plan_roots

REPO_ROOT = Path(__file__).resolve().parents[3]
UMBRELLA_LABEL = "umbrella"
DONE = "implementing-done"
UNREADABLE = "読めない"
UNKNOWN = "不明"
LOCK_TIMEOUT = 15  # seconds for one git command
HEADER = ("リポジトリ", "プラン", "status", "今のステップ", "paused", "着手者")


@dataclass(frozen=True)
class Row:
    repo: str
    name: str
    status: str
    step: str = "-"
    paused: str = "-"
    owner: str = ""  # empty: the locks were not read


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_linter(root: Path) -> ModuleType:
    """``plans/lint_plans.py``, so that the list reads frontmatter exactly as the lint does."""
    return load_module("lint_plans", root / LINTER)


def load_locker(root: Path, linter: ModuleType) -> ModuleType:
    """``plans/plan_lock.py``, which imports the linter by its plain name."""
    sys.modules["lint_plans"] = linter
    return load_module("plan_lock", root / LOCKER)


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
        label = UMBRELLA_LABEL if repo == repo_git.UMBRELLA else repo
        for name, path in plan_files(root / plans, linter):
            row = read_row(label, name, path, linter.parse_frontmatter)
            if row.status != DONE:
                rows.append(row)
    return rows


def owner_cell(locker: ModuleType, record: dict | None) -> str:
    if record is None:
        return UNREADABLE
    if record["state"] == "released":
        return "-"
    return locker.printable(f"{record['owner']} ({locker.elapsed(record['started_at'])})")


def read_owners(plans: Path, names: list[str], locker: ModuleType) -> dict[str, str]:
    """The owner cell of each plan in one plan folder. Raises ``locker.LockError``."""
    plans = plans.resolve()
    locks = locker.Locks(plans, timeout=LOCK_TIMEOUT)
    refs = locks.remote_refs(f"{locker.REF_ROOT}*")
    wanted = {}
    for name in names:
        folder, plan, _ = locker.find_plan(plans / name)
        ref, _ = locks.ref(folder, plan)
        if ref in refs:
            wanted[name] = ref
    missing = [ref for ref in wanted.values() if not locks.git.has_commit(refs[ref])]
    if missing:
        locks.fetch(*missing)
    return {
        name: owner_cell(locker, locks.read_record(refs[wanted[name]])) if name in wanted else "-"
        for name in names
    }


def with_owners(root: Path, rows: list[Row], locker: ModuleType) -> tuple[list[Row], list[str]]:
    """The rows with their owners, and a warning for each repository that could not be read."""
    names: dict[str, list[str]] = {}
    for row in rows:
        names.setdefault(row.repo, []).append(row.name)

    def read(repo: str) -> tuple[dict[str, str], str | None]:
        folder = root if repo == UMBRELLA_LABEL else root / repo
        try:
            return read_owners(folder / PLANS, names[repo], locker), None
        except locker.LockError as error:
            return {}, f"{repo}: 着手者を取得できない: {error}"

    if not names:
        return rows, []
    with ThreadPoolExecutor(max_workers=len(names)) as pool:
        results = dict(zip(names, pool.map(read, names)))
    warnings = [warning for _, warning in results.values() if warning]
    return [
        replace(row, owner=results[row.repo][0].get(row.name, UNKNOWN)) for row in rows
    ], warnings


def width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def table(rows: list[Row]) -> str:
    lines = [HEADER, *(astuple(row) for row in rows)]
    if not any(row.owner for row in rows):
        lines = [line[:-1] for line in lines]
    widths = [max(map(width, column)) for column in zip(*lines)]
    return "\n".join(
        "  ".join(cell + " " * (w - width(cell)) for cell, w in zip(line, widths)).rstrip()
        for line in lines
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--locks", action="store_true", help="各リモートに問い合わせて、着手者と経過時間も出す"
    )
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    linter = load_linter(REPO_ROOT)
    rows, warnings = collect(REPO_ROOT, linter), []
    if args.locks:
        rows, warnings = with_owners(REPO_ROOT, rows, load_locker(REPO_ROOT, linter))
    print(table(rows) if rows else "未完了のプランは無い")
    for warning in warnings:
        print(f"warn : {warning}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
