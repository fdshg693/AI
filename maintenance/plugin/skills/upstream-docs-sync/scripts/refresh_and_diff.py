"""Refresh one upstream documentation target and write semantic unified diffs.

Targets are declared in ../targets.toml. Each target names the generator
scripts to run, the output files they write, and where to look for the skills
that may need updating. This script holds no target-specific values.

Usage:
    python refresh_and_diff.py              # list targets (same as --list)
    python refresh_and_diff.py --list
    python refresh_and_diff.py <id>         # run generators, diff, update state
    python refresh_and_diff.py <id> --no-fetch
                                            # diff state vs current output only

Generators stamp their output with the fetch time. Lines matching each
output's volatile patterns (default: ``fetched_at:``) are removed before
comparing, so a refresh with unchanged content is reported as unchanged.

The diff is computed against this script's own record of each output as of its
last run (stored under state/<id>/), not against the output file's content
right before the fetch. If the output was changed through some other route
between runs (a direct run of the generator, a manual edit, a git checkout,
...), diffing against it would either hide the change or resurrect changes
already reviewed. Diffing against our own last-seen record avoids both, at the
accepted cost of occasionally re-reporting a change already picked up
elsewhere. On a first run (no state file yet) the current output is the
baseline.

Each output's diff is written to its own file under
temp/upstream-docs-sync/diff/<id>/, so a caller can hand individual files to a
subagent for summarization rather than loading the full diff content directly.
"""

from __future__ import annotations

import argparse
import difflib
import re
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path


DEFAULT_VOLATILE = (r"^\s*fetched_at:.*$",)
DIFF_DIR_RELATIVE = Path("temp/upstream-docs-sync/diff")


@dataclass(frozen=True)
class Generator:
    script: Path
    args: tuple[str, ...]


@dataclass(frozen=True)
class Output:
    path: Path
    volatile: tuple[re.Pattern[str], ...]


@dataclass(frozen=True)
class Target:
    id: str
    label: str
    skills_dir: str
    catalog: str
    hint: str
    generators: tuple[Generator, ...]
    outputs: tuple[Output, ...]


@dataclass(frozen=True)
class RunResult:
    generator: Generator
    returncode: int
    output: str


def skill_dir() -> Path:
    return Path(__file__).resolve().parents[1]


def find_repo_root() -> Path:
    """Resolve the repo root from this script's fixed location.

    This script always lives at
    <repo_root>/maintenance/plugin/skills/upstream-docs-sync/scripts/, so the
    root is derived by a fixed number of parent hops rather than searching for
    a .git directory (this repo isn't always a git checkout).
    """
    return Path(__file__).resolve().parents[5]


def load_targets(repo_root: Path) -> list[Target]:
    config_path = skill_dir() / "targets.toml"
    with config_path.open("rb") as f:
        config = tomllib.load(f)

    targets: list[Target] = []
    for raw in config.get("targets", []):
        generators = tuple(
            Generator(repo_root / g["script"], tuple(g.get("args", [])))
            for g in raw.get("generators", [])
        )
        outputs = tuple(
            Output(
                repo_root / o["path"],
                tuple(re.compile(p, re.MULTILINE) for p in o.get("volatile", DEFAULT_VOLATILE)),
            )
            for o in raw.get("outputs", [])
        )
        targets.append(
            Target(
                id=raw["id"],
                label=raw.get("label", raw["id"]),
                skills_dir=raw.get("skills_dir", ""),
                catalog=raw.get("catalog", ""),
                hint=raw.get("hint", ""),
                generators=generators,
                outputs=outputs,
            )
        )
    ids = [t.id for t in targets]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise SystemExit(f"duplicate target id in targets.toml: {', '.join(duplicates)}")
    return targets


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def normalize(text: str, output: Output) -> str:
    """Remove volatile lines while preserving all semantic content."""
    text = text.replace("\r\n", "\n")
    for pattern in output.volatile:
        text = pattern.sub("", text)
    return text


def read_normalized(output: Output) -> str:
    if not output.path.is_file():
        return ""
    return normalize(output.path.read_text(encoding="utf-8"), output)


def state_path(state_dir: Path, output: Output, repo_root: Path) -> Path:
    # Named after the output path (not the label), so renaming a label never
    # silently drops the baseline.
    relative = output.path.relative_to(repo_root)
    return state_dir / f"{slugify(relative.as_posix())}.snapshot"


def diff_name(output: Output, target: Target, repo_root: Path) -> str:
    # Relative to skills_dir when possible, to keep names short but unique.
    base = repo_root / target.skills_dir if target.skills_dir else repo_root
    try:
        relative = output.path.relative_to(base)
    except ValueError:
        relative = output.path.relative_to(repo_root)
    return slugify(relative.as_posix())


def read_baseline(state_dir: Path, output: Output, repo_root: Path) -> str:
    path = state_path(state_dir, output, repo_root)
    if path.is_file():
        return normalize(path.read_text(encoding="utf-8"), output)
    return read_normalized(output)


def run_generator(generator: Generator, repo_root: Path) -> RunResult:
    if not generator.script.is_file():
        return RunResult(generator, 1, f"script not found: {generator.script}")
    # Use `uv run` so the project's .venv (with yaml/requests etc.) is picked
    # up regardless of which Python interpreter launched this script.
    command = [
        "uv",
        "run",
        "--project",
        str(repo_root),
        "python",
        str(generator.script),
        *generator.args,
    ]
    completed = subprocess.run(
        command,
        cwd=generator.script.parent,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    output = "\n".join(
        part for part in (completed.stdout.strip(), completed.stderr.strip()) if part
    )
    return RunResult(generator, completed.returncode, output)


def build_diff(before: str, after: str, relative_path: Path) -> str:
    if before == after:
        return ""
    relative = relative_path.as_posix()
    lines = difflib.unified_diff(
        before.splitlines(keepends=True),
        after.splitlines(keepends=True),
        fromfile=f"before/{relative}",
        tofile=f"after/{relative}",
    )
    return "".join(lines)


def print_list(targets: list[Target]) -> None:
    print("upstream-docs-sync targets (maintenance/plugin/skills/upstream-docs-sync/targets.toml)")
    for target in targets:
        print(f"- {target.id}: {target.label} (skills: {target.skills_dir})")


def run_target(target: Target, repo_root: Path, fetch: bool) -> int:
    state_dir = skill_dir() / "state" / target.id
    before = {o.path: read_baseline(state_dir, o, repo_root) for o in target.outputs}

    results: list[RunResult] = []
    if fetch:
        results = [run_generator(g, repo_root) for g in target.generators]
    failed = any(r.returncode != 0 for r in results)

    diff_dir = repo_root / DIFF_DIR_RELATIVE / target.id
    diff_dir.mkdir(parents=True, exist_ok=True)
    # Clear this target's previous diff files so a caller never mistakes a
    # stale file for this run's output. Other targets' diffs are left alone.
    for stale in diff_dir.glob("*.diff"):
        stale.unlink()

    written: list[Path] = []
    for output in target.outputs:
        relative_path = output.path.relative_to(repo_root)
        after = read_normalized(output)
        diff = build_diff(before[output.path], after, relative_path)
        if diff:
            diff_path = diff_dir / f"{diff_name(output, target, repo_root)}.diff"
            diff_path.write_text(diff, encoding="utf-8")
            written.append(diff_path.relative_to(repo_root))
        # Record this run's content as the next baseline. Skip it with
        # --no-fetch (nothing was fetched) and when a generator failed (the
        # output may be stale or partial; keep the old baseline so nothing is
        # lost).
        if fetch and not failed:
            path = state_path(state_dir, output, repo_root)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(after, encoding="utf-8")

    print(f"upstream-docs-sync: {target.id} ({target.label})")
    print(f"- skills_dir: {target.skills_dir}")
    print(f"- catalog: {target.catalog}")
    print(f"- hint: {target.hint}")
    if not fetch:
        print("- Fetch: skipped (--no-fetch); state not updated")
    for result in results:
        status = "OK" if result.returncode == 0 else f"FAILED ({result.returncode})"
        print(f"- Generator {result.generator.script.relative_to(repo_root).as_posix()}: {status}")
        if result.output:
            print(result.output)
    if failed:
        print("- State: not updated because a generator failed")
    print(f"- Diff folder: {(DIFF_DIR_RELATIVE / target.id).as_posix()}/ ({len(written)} file(s))")
    for path in written:
        print(f"  - {path.as_posix()}")
    print(f"- Semantic changes: {'yes' if written else 'no'}")

    # Keep diff files available even when a generator fails, so the skill can
    # report the failure without hiding what was collected.
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("target", nargs="?", help="target id from targets.toml")
    parser.add_argument("--list", action="store_true", help="list targets and exit")
    parser.add_argument(
        "--no-fetch",
        action="store_true",
        help="do not run generators; compare state with the current output only",
    )
    args = parser.parse_args(argv)

    repo_root = find_repo_root()
    targets = load_targets(repo_root)

    if args.list or not args.target:
        print_list(targets)
        return 0

    by_id = {t.id: t for t in targets}
    target = by_id.get(args.target)
    if target is None:
        print(f"unknown target: {args.target}", file=sys.stderr)
        print_list(targets)
        return 2
    return run_target(target, repo_root, fetch=not args.no_fetch)


if __name__ == "__main__":
    raise SystemExit(main())
