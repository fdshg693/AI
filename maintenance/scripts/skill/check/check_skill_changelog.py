"""Check the CHANGELOG.md that sits next to a SKILL.md.

``skill-tools skills update`` reads it from the source and shows the releases an update
passes through. A release it cannot read is dropped without a message, so this reports:

1. a level-2 heading that is not ``## X.Y.Z - YYYY-MM-DD``, or whose date does not exist
2. releases that are not newest first, or are listed twice
3. a release newer than the skill's ``meta.version``
4. a ``meta.version`` that is not ``X.Y.Z``, which cannot be compared with the releases

A version without a release is fine: changes that do not matter to users are not listed
(maintenance/docs/skill-tools-contract.md).

Both files are read from the index, so a version bump that is not staged does not count.
Inside a hook (``PRECOMMIT_ORIGIN``) only the skills of the committed repository with a
staged CHANGELOG.md or SKILL.md are checked, otherwise every tracked one of every
repository. A CHANGELOG.md without a SKILL.md beside it (tools, templates) is not a
skill's and is ignored.

Wired into ``precommit check`` and CI; run manually with
``just --justfile maintenance/scripts/justfile skill-changelog-check``.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path, PurePosixPath

import repo_git
from skill.util.skill_frontmatter import (
    EXPERIMENTS_DIRECTORY,
    is_marked_not_skill,
    parse_frontmatter,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
CHANGELOG = "CHANGELOG.md"
SKILL_MD = "SKILL.md"

_NUMBER = r"(0|[1-9][0-9]*)"
_VERSION = re.compile(rf"{_NUMBER}\.{_NUMBER}\.{_NUMBER}")
_RELEASE = re.compile(r"(\S+) - ([0-9]{4}-[0-9]{2}-[0-9]{2})")
# Same headings as the reader: tools/skill-tools/skill_tools/templates/merge.py.
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_HEADING = re.compile(r"##[ \t]+(.*?)[ \t]*#*[ \t]*")


def parse_version(value: object) -> tuple[int, int, int] | None:
    match = _VERSION.fullmatch(value) if isinstance(value, str) else None
    return None if match is None else (int(match[1]), int(match[2]), int(match[3]))


def _release_headings(text: str) -> Iterator[tuple[int, str]]:
    """``(line, title)`` of every level-2 heading outside fenced code blocks."""
    fence = ""
    for number, line in enumerate(text.split("\n"), start=1):
        match = _FENCE.fullmatch(line)
        if fence:
            if match and match[1].startswith(fence) and not match[2].strip():
                fence = ""
        elif match:
            fence = match[1]
        elif heading := _HEADING.fullmatch(line):
            yield number, heading[1]


def _is_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_text(changelog: str, meta_version: object) -> list[tuple[int, str]]:
    """``(line, message)`` violations of one CHANGELOG.md. Line 0 means the SKILL.md."""
    found: list[tuple[int, str]] = []
    releases: list[tuple[int, str, tuple[int, int, int]]] = []
    for line, title in _release_headings(changelog):
        match = _RELEASE.fullmatch(title)
        version = parse_version(match[1]) if match else None
        if match is None or version is None:
            found.append((line, f"`## {title}` is not in the form `## X.Y.Z - YYYY-MM-DD`"))
            continue
        if not _is_date(match[2]):
            found.append((line, f"the date {match[2]} does not exist"))
        releases.append((line, match[1], version))

    seen: dict[str, int] = {}
    above: tuple[str, tuple[int, int, int]] | None = None
    for line, label, version in releases:
        if label in seen:
            found.append((line, f"{label} is also listed on line {seen[label]}"))
            continue
        seen[label] = line
        if above is not None and version > above[1]:
            found.append((line, f"{label} is below the older {above[0]}; put the newest first"))
        above = (label, version)

    current = parse_version(meta_version)
    if current is None:
        shown = "missing" if meta_version is None else f"{meta_version!r}"
        found.append(
            (0, f"meta.version is {shown}; a skill with a {CHANGELOG} needs the form X.Y.Z")
        )
    else:
        found.extend(
            (line, f"{label} is newer than meta.version {meta_version}")
            for line, label, version in releases
            if version > current
        )
    return sorted(found)


def target_directories(root: Path) -> list[str]:
    """Umbrella-relative folders to look at (see the module docstring)."""
    if repo_git.hook_origin() is None:
        names, paths = {CHANGELOG}, repo_git.tracked_files(root)
    else:
        names, paths = {CHANGELOG, SKILL_MD}, repo_git.scoped_staged_files(root)
    folders = {
        path.parent.as_posix()
        for path in map(PurePosixPath, paths)
        if path.name in names and path.parts[0] != EXPERIMENTS_DIRECTORY
    }
    return sorted(
        folder for folder in folders if not is_marked_not_skill(root / folder / SKILL_MD, root)
    )


def check(root: Path) -> list[str]:
    """Return ``path:line: message`` lines."""
    violations: list[str] = []
    for folder in target_directories(root):
        changelog_path, skill_path = f"{folder}/{CHANGELOG}", f"{folder}/{SKILL_MD}"
        changelog = repo_git.show(root, "", changelog_path)  # `git show :<path>`: the index
        skill = repo_git.show(root, "", skill_path) if changelog is not None else None
        if changelog is None or skill is None:
            continue
        frontmatter = parse_frontmatter(root / skill_path, skill)
        meta = frontmatter.data.get("meta") if frontmatter else None
        version = meta.get("version") if isinstance(meta, dict) else None
        for line, message in check_text(changelog, version):
            where = f"{changelog_path}:{line}" if line else skill_path
            violations.append(f"{where}: {message}")
    return violations


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    try:
        violations = check(REPO_ROOT)
    except RuntimeError as exc:
        print(f"check_skill_changelog: {exc}", file=sys.stderr)
        return 1
    if not violations:
        return 0
    print("Skill CHANGELOG.md violations (fix by hand; nothing was rewritten):", file=sys.stderr)
    for line in violations:
        print(f"  {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
