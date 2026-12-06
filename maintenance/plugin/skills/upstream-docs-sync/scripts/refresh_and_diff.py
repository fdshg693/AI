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
elsewhere. Without a state file the current output is the baseline. On a
target's first run (no state yet at all), an output that does not exist before
the fetch (e.g. a gitignored output on a fresh clone) is recorded as the
baseline without a diff, so its whole content is not reported as added.

An output is either a fixed ``path`` or a ``glob`` (for generators that write
a variable set of files). For a glob, the files matched before and after the
fetch are compared as a union: a new file becomes a whole-file addition and a
vanished file a whole-file deletion. The files each glob matched are recorded
in state/<id>/manifest.txt so a file deleted between runs is still noticed.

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
MANIFEST_NAME = "manifest.txt"


@dataclass(frozen=True)
class Generator:
    script: Path
    args: tuple[str, ...]


@dataclass(frozen=True)
class Output:
    """One ``[[targets.outputs]]`` entry: a fixed path or a glob."""

    key: str  # the path or glob as written, relative to the repo root
    is_glob: bool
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
        outputs: list[Output] = []
        for o in raw.get("outputs", []):
            if ("path" in o) == ("glob" in o):
                raise SystemExit(
                    f"target {raw['id']}: each output needs exactly one of 'path' or 'glob'"
                )
            outputs.append(
                Output(
                    key=o.get("path") or o["glob"],
                    is_glob="glob" in o,
                    volatile=tuple(
                        re.compile(p, re.MULTILINE) for p in o.get("volatile", DEFAULT_VOLATILE)
                    ),
                )
            )
        targets.append(
            Target(
                id=raw["id"],
                label=raw.get("label", raw["id"]),
                skills_dir=raw.get("skills_dir", ""),
                catalog=raw.get("catalog", ""),
                hint=raw.get("hint", ""),
                generators=generators,
                outputs=tuple(outputs),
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


def read_normalized(path: Path, output: Output) -> str | None:
    """Return the normalized content, or None when the file does not exist."""
    if not path.is_file():
        return None
    return normalize(path.read_text(encoding="utf-8"), output)


def expand(output: Output, repo_root: Path) -> set[Path]:
    if not output.is_glob:
        return {repo_root / output.key}
    return {p for p in repo_root.glob(output.key) if p.is_file()}


def state_path(state_dir: Path, path: Path, repo_root: Path) -> Path:
    # Named after the output path (not the label), so renaming a label never
    # silently drops the baseline.
    relative = path.relative_to(repo_root)
    return state_dir / f"{slugify(relative.as_posix())}.snapshot"


def diff_name(path: Path, target: Target, repo_root: Path) -> str:
    # Relative to skills_dir when possible, to keep names short but unique.
    base = repo_root / target.skills_dir if target.skills_dir else repo_root
    try:
        relative = path.relative_to(base)
    except ValueError:
        relative = path.relative_to(repo_root)
    return slugify(relative.as_posix())


def read_manifest(state_dir: Path, repo_root: Path) -> dict[str, set[Path]]:
    """Map each glob to the files it matched on the last recorded run."""
    manifest: dict[str, set[Path]] = {}
    path = state_dir / MANIFEST_NAME
    if not path.is_file():
        return manifest
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, relative = line.partition("\t")
        if sep:
            manifest.setdefault(key, set()).add(repo_root / relative)
    return manifest


def write_manifest(state_dir: Path, files: dict[Path, Output], repo_root: Path) -> None:
    lines = sorted(
        f"{output.key}\t{path.relative_to(repo_root).as_posix()}"
        for path, output in files.items()
        if output.is_glob
    )
    (state_dir / MANIFEST_NAME).write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")


def read_baseline(state_dir: Path, path: Path, output: Output, repo_root: Path) -> str | None:
    snapshot = state_path(state_dir, path, repo_root)
    if snapshot.is_file():
        return normalize(snapshot.read_text(encoding="utf-8"), output)
    return read_normalized(path, output)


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
    first_run = not any(state_dir.glob("*.snapshot"))
    manifest = read_manifest(state_dir, repo_root)

    # Files to compare, each with the output entry it came from. For a glob,
    # include the files it matched last time so deletions are noticed.
    files: dict[Path, Output] = {}
    for output in target.outputs:
        for path in expand(output, repo_root) | manifest.get(output.key, set()):
            files.setdefault(path, output)
    existed_before = {path for path in files if path.is_file()}
    has_state = {path for path in files if state_path(state_dir, path, repo_root).is_file()}
    before = {path: read_baseline(state_dir, path, o, repo_root) for path, o in files.items()}

    results: list[RunResult] = []
    if fetch:
        results = [run_generator(g, repo_root) for g in target.generators]
    failed = any(r.returncode != 0 for r in results)

    for output in target.outputs:
        for path in expand(output, repo_root):
            files.setdefault(path, output)
            before.setdefault(path, None)

    diff_dir = repo_root / DIFF_DIR_RELATIVE / target.id
    diff_dir.mkdir(parents=True, exist_ok=True)
    # Clear this target's previous diff files so a caller never mistakes a
    # stale file for this run's output. Other targets' diffs are left alone.
    for stale in diff_dir.glob("*.diff"):
        stale.unlink()

    record = fetch and not failed
    written: list[Path] = []
    baselined: list[Path] = []
    for path in sorted(files):
        output = files[path]
        relative_path = path.relative_to(repo_root)
        after = read_normalized(path, output)
        if first_run and path not in has_state and path not in existed_before:
            # Nothing to compare against yet: record, do not report as added.
            if after is not None:
                baselined.append(relative_path)
        else:
            diff = build_diff(before[path] or "", after or "", relative_path)
            if diff:
                diff_path = diff_dir / f"{diff_name(path, target, repo_root)}.diff"
                diff_path.write_text(diff, encoding="utf-8")
                written.append(diff_path.relative_to(repo_root))
        # Record this run's content as the next baseline. Skip it with
        # --no-fetch (nothing was fetched) and when a generator failed (the
        # output may be stale or partial; keep the old baseline so nothing is
        # lost).
        if record:
            snapshot = state_path(state_dir, path, repo_root)
            if after is None:
                snapshot.unlink(missing_ok=True)
            else:
                snapshot.parent.mkdir(parents=True, exist_ok=True)
                snapshot.write_text(after, encoding="utf-8")
    if record:
        state_dir.mkdir(parents=True, exist_ok=True)
        present = {path: output for path, output in files.items() if path.is_file()}
        write_manifest(state_dir, present, repo_root)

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
    if baselined:
        verb = "created" if record else "would be created (state not updated)"
        print(
            f"- Baseline {verb}: {len(baselined)} file(s) had no earlier output; no diff for them"
        )
        for path in baselined:
            print(f"  - {path.as_posix()}")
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
