"""Files the static analysis looks at.

Targets come from the git index of the umbrella and every checked-out submodule
(:func:`repo_git.tracked_files`), never from walking the file system, so
junctions (``.links.yaml``), ``node_modules`` and gitignored generated copies
are left out by construction. Tracked generated files and intentional copies
are removed with :data:`EXCLUDE_PATTERNS` and :data:`PLAN_SCRIPT_GLOBS`.

The index is what counts: an untracked new file is not analysed, and a file
deleted in the working tree but still in the index is skipped.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

import repo_git

PYTHON_SUFFIXES = frozenset({".py"})
TS_SUFFIXES = frozenset({".ts", ".tsx", ".js", ".mjs", ".cjs", ".astro"})

# fnmatch patterns over umbrella-relative posix paths (`*` also matches `/`).
EXCLUDE_PATTERNS: tuple[str, ...] = (
    # agent-tooling's per-tool copies of the hooks, regenerated from hooks/scenarios.
    "agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/*",
    # Workflow scripts: top-level `return`, which TS/JS parsers reject.
    ".claude/workflows/*",
    # Installed copies of templates/core/*/references (the starter repositories).
    "templates/starter/*",
    # vulture whitelists: bare names that only exist to be counted as used.
    "maintenance/scripts/analysis/whitelist/*",
)

# Throwaway experiment scripts attached to plans, in the umbrella and in a submodule. Full
# matches (`*` stops at `/`), so that templates/core/plans is not taken for a plan folder.
PLAN_SCRIPT_GLOBS: tuple[str, ...] = ("plans/*/rough/**", "*/plans/*/rough/**")


@dataclass
class Targets:
    python: list[str] = field(default_factory=list)
    ts: list[str] = field(default_factory=list)
    # "." for the umbrella, otherwise the submodule path.
    repos: list[str] = field(default_factory=list)
    # Submodules declared in .gitmodules but not checked out.
    skipped_repos: list[str] = field(default_factory=list)
    excluded: int = 0

    def to_dict(self) -> dict[str, object]:
        return {
            "repos": self.repos,
            "skipped_repos": self.skipped_repos,
            "python": len(self.python),
            "ts": len(self.ts),
            "excluded": self.excluded,
        }


def is_excluded(path: str, patterns: tuple[str, ...] = EXCLUDE_PATTERNS) -> bool:
    return any(fnmatchcase(path, pattern) for pattern in patterns) or any(
        PurePosixPath(path).full_match(glob) for glob in PLAN_SCRIPT_GLOBS
    )


def classify(
    paths: list[str], *, exists=None, patterns: tuple[str, ...] = EXCLUDE_PATTERNS
) -> tuple[list[str], list[str], int]:
    """Split tracked paths into (python, ts, excluded count).

    ``exists`` decides whether a path is still in the working tree (a callable
    taking the posix path); paths it rejects are dropped without counting.
    """
    python: list[str] = []
    ts: list[str] = []
    excluded = 0
    for path in sorted(set(paths)):
        suffix = PurePosixPath(path).suffix
        if suffix in PYTHON_SUFFIXES:
            bucket = python
        elif suffix in TS_SUFFIXES:
            bucket = ts
        else:
            continue
        if is_excluded(path, patterns):
            excluded += 1
            continue
        if exists is not None and not exists(path):
            continue
        bucket.append(path)
    return python, ts, excluded


def collect(root: Path) -> Targets:
    checked_out = repo_git.submodule_paths(root)
    declared = repo_git.submodule_urls(root)
    python, ts, excluded = classify(
        repo_git.tracked_files(root), exists=lambda path: (root / path).is_file()
    )
    return Targets(
        python=python,
        ts=ts,
        repos=[repo_git.UMBRELLA, *sorted(checked_out)],
        skipped_repos=sorted(set(declared) - set(checked_out)),
        excluded=excluded,
    )


def write_lists(targets: Targets, out_dir: Path) -> dict[str, Path]:
    """Write the target lists for external tools (one umbrella-relative path per line).

    Tools read them with the umbrella root as working directory. Also writes
    ``targets.json`` with the counts and the analysed/skipped repositories.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    for name, paths in (("python", targets.python), ("ts", targets.ts)):
        path = out_dir / f"targets-{name}.txt"
        path.write_text("".join(f"{item}\n" for item in paths), encoding="utf-8")
        written[name] = path
    summary = out_dir / "targets.json"
    summary.write_text(
        json.dumps(targets.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    written["summary"] = summary
    return written
