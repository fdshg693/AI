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
temp/upstream-docs-sync/diff/<id>/, so a caller can hand them to subagents for
summarization rather than loading the full diff content directly. A diff larger
than PIECE_BYTES is split at hunk boundaries into ``<name>.partNN.diff`` files.
The pieces are then packed into bundles of at most PIECE_BYTES each, and every
bundle's piece list is written to ``_bundle-NN.txt`` (absolute paths, one per
line): the caller starts one summarizing subagent per bundle. An output whose
diff exceeds OVERSIZE_BYTES is still written but left out of the bundles, so the
caller can ask the user before spending a large number of subagents on it.
``_index.tsv`` lists every piece with its size and bundle. Standard output
carries only counts, the largest pieces, and the bundle files, so the caller's
context stays small; generator output is shown only when a generator fails.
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
INDEX_NAME = "_index.tsv"
BUNDLE_PREFIX = "_bundle-"
# Upper bound of one diff piece and of one bundle (what one summarizing
# subagent reads). Large enough to keep small diffs together, small enough for
# a Haiku context with room to spare.
PIECE_BYTES = 200_000
# An output whose diff is larger than this is not bundled for summarization;
# the caller asks the user first (e.g. llms-full.txt rewritten as a whole).
OVERSIZE_BYTES = 3_000_000
# Above this many pieces, stdout shows only the largest and points at the index.
LIST_LIMIT = 10
# Lines of a failed generator's output to show.
FAILURE_TAIL_LINES = 20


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


@dataclass(frozen=True)
class Piece:
    path: Path  # the diff file written
    output: Path  # the output file it came from, relative to the repo root
    size: int  # bytes
    lines: int


HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def split_hunk(hunk: str, limit: int) -> list[str]:
    """Split one hunk larger than ``limit`` bytes at line boundaries.

    Each sub-hunk gets a recomputed ``@@`` header, so every piece remains a
    valid diff. A line is never cut. (A whole-page rewrite of llms-full.txt
    produces single hunks of several MB, so cutting only between hunks is not
    enough.)
    """
    lines = hunk.splitlines(keepends=True)
    match = HUNK_HEADER.match(lines[0])
    if len(hunk.encode("utf-8")) <= limit or match is None:
        return [hunk]
    old_line, new_line = int(match.group(1)), int(match.group(3))
    if match.group(2) == "0":
        old_line += 1
    if match.group(4) == "0":
        new_line += 1

    def header(old_start: int, old_count: int, new_start: int, new_count: int) -> str:
        old_start = old_start - 1 if old_count == 0 else old_start
        new_start = new_start - 1 if new_count == 0 else new_start
        return f"@@ -{old_start},{old_count} +{new_start},{new_count} @@\n"

    pieces: list[str] = []
    body: list[str] = []
    size = 0
    start = (old_line, new_line)
    counts = [0, 0]
    for line in lines[1:]:
        line_size = len(line.encode("utf-8"))
        if body and size + line_size > limit:
            pieces.append(header(start[0], counts[0], start[1], counts[1]) + "".join(body))
            start = (start[0] + counts[0], start[1] + counts[1])
            body, size, counts = [], 0, [0, 0]
        body.append(line)
        size += line_size
        if not line.startswith("+"):
            counts[0] += 1
        if not line.startswith("-"):
            counts[1] += 1
    if body:
        pieces.append(header(start[0], counts[0], start[1], counts[1]) + "".join(body))
    return pieces


def split_diff(diff: str, limit: int) -> list[str]:
    """Split a unified diff into pieces of at most about ``limit`` bytes.

    Cuts between hunks where possible; a hunk larger than ``limit`` is cut at
    line boundaries (split_hunk). Every piece repeats the ``---``/``+++``
    header so each stays a valid diff.
    """
    if len(diff.encode("utf-8")) <= limit:
        return [diff]
    lines = diff.splitlines(keepends=True)
    header, body = "".join(lines[:2]), lines[2:]
    hunks: list[str] = []
    for line in body:
        if line.startswith("@@") or not hunks:
            hunks.append(line)
        else:
            hunks[-1] += line
    # Leave room for the file header repeated on every piece.
    hunks = [
        part for hunk in hunks for part in split_hunk(hunk, limit - len(header.encode("utf-8")))
    ]
    pieces: list[str] = []
    current = ""
    for hunk in hunks:
        if current and len((header + current + hunk).encode("utf-8")) > limit:
            pieces.append(header + current)
            current = ""
        current += hunk
    if current:
        pieces.append(header + current)
    return pieces


def bundle_pieces(pieces: list[Piece], limit: int) -> list[list[Piece]]:
    """Pack pieces, in order, into bundles of at most ``limit`` bytes."""
    bundles: list[list[Piece]] = []
    size = 0
    for piece in pieces:
        if not bundles or (bundles[-1] and size + piece.size > limit):
            bundles.append([])
            size = 0
        bundles[-1].append(piece)
        size += piece.size
    return bundles


def human_size(size: int) -> str:
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f}MB"
    if size >= 1_000:
        return f"{size / 1_000:.0f}KB"
    return f"{size}B"


def tail(text: str, count: int) -> str:
    lines = text.splitlines()
    shown = lines[-count:]
    prefix = (
        [f"    ... ({len(lines) - count} earlier line(s) omitted)"] if len(lines) > count else []
    )
    return "\n".join(prefix + [f"    {line}" for line in shown])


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
    for pattern in ("*.diff", INDEX_NAME, f"{BUNDLE_PREFIX}*.txt"):
        for stale in diff_dir.glob(pattern):
            stale.unlink()

    record = fetch and not failed
    pieces: list[Piece] = []
    oversize: list[tuple[Path, int, int]] = []  # output, diff bytes, piece count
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
                name = diff_name(path, target, repo_root)
                parts = split_diff(diff, PIECE_BYTES)
                written_parts: list[Piece] = []
                for number, part in enumerate(parts, start=1):
                    suffix = f".part{number:02d}" if len(parts) > 1 else ""
                    diff_path = diff_dir / f"{name}{suffix}.diff"
                    diff_path.write_text(part, encoding="utf-8")
                    written_parts.append(
                        Piece(
                            diff_path,
                            relative_path,
                            len(part.encode("utf-8")),
                            part.count("\n"),
                        )
                    )
                pieces.extend(written_parts)
                total = len(diff.encode("utf-8"))
                if total > OVERSIZE_BYTES:
                    oversize.append((relative_path, total, len(parts)))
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

    oversize_outputs = {output for output, _, _ in oversize}
    bundles = bundle_pieces([p for p in pieces if p.output not in oversize_outputs], PIECE_BYTES)
    bundle_of: dict[Path, str] = {}
    bundle_files: list[tuple[Path, list[Piece]]] = []
    for number, bundle in enumerate(bundles, start=1):
        bundle_file = diff_dir / f"{BUNDLE_PREFIX}{number:02d}.txt"
        bundle_file.write_text("".join(f"{p.path}\n" for p in bundle), encoding="utf-8")
        bundle_files.append((bundle_file, bundle))
        for piece in bundle:
            bundle_of[piece.path] = f"{number:02d}"
    if pieces:
        rows = ["bundle\tbytes\tlines\tdiff\toutput"]
        rows += [
            f"{bundle_of.get(p.path, '-')}\t{p.size}\t{p.lines}\t"
            f"{p.path.relative_to(repo_root).as_posix()}\t{p.output.as_posix()}"
            for p in pieces
        ]
        (diff_dir / INDEX_NAME).write_text("".join(f"{row}\n" for row in rows), encoding="utf-8")

    print(f"upstream-docs-sync: {target.id} ({target.label})")
    print(f"- skills_dir: {target.skills_dir}")
    print(f"- catalog: {target.catalog}")
    print(f"- hint: {target.hint}")
    if not fetch:
        print("- Fetch: skipped (--no-fetch); state not updated")
    for result in results:
        status = "OK" if result.returncode == 0 else f"FAILED ({result.returncode})"
        print(f"- Generator {result.generator.script.relative_to(repo_root).as_posix()}: {status}")
        # A successful generator's own log is noise for the caller; keep only
        # the tail of a failure, which is what step 3 needs to diagnose it.
        if result.returncode != 0 and result.output:
            print(tail(result.output, FAILURE_TAIL_LINES))
    if failed:
        print("- State: not updated because a generator failed")
    if baselined:
        verb = "created" if record else "would be created (state not updated)"
        print(
            f"- Baseline {verb}: {len(baselined)} file(s) had no earlier output; no diff for them"
        )
        for path in baselined:
            print(f"  - {path.as_posix()}")
    total = sum(p.size for p in pieces)
    print(f"- Diff folder: {diff_dir}/ ({len(pieces)} file(s), {human_size(total)})")
    if len(pieces) <= LIST_LIMIT:
        shown = pieces
    else:
        # Oversize parts are reported on their own line below; listing them
        # here would crowd out the bundled diffs the caller actually sends on.
        bundled = [p for p in pieces if p.output not in oversize_outputs]
        shown = sorted(bundled, key=lambda p: -p.size)[:5]
        print(
            f"  largest {len(shown)} bundled of {len(pieces)} "
            f"(Oversize parts excluded; all in {INDEX_NAME}):"
        )
    for piece in shown:
        print(f"  - {piece.path.name} ({human_size(piece.size)})")
    if pieces:
        print(f"- Index: {diff_dir / INDEX_NAME}")
    if bundle_files:
        print(f"- Bundles: {len(bundle_files)} (one summarizing subagent per bundle file)")
        for bundle_file, bundle in bundle_files[:LIST_LIMIT]:
            size = human_size(sum(p.size for p in bundle))
            print(f"  - {bundle_file} ({len(bundle)} file(s), {size})")
        if len(bundle_files) > LIST_LIMIT:
            print(f"  ... {len(bundle_files) - LIST_LIMIT} more ({BUNDLE_PREFIX}*.txt)")
    for output, size, count in oversize:
        print(
            f"- Oversize (not bundled; ask the user before summarizing): "
            f"{output.as_posix()} ({human_size(size)}, {count} part(s))"
        )
    print(f"- Semantic changes: {'yes' if pieces else 'no'}")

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
