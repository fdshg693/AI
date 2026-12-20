"""Check YAML files for duplicate mapping keys, and the declared lists for their order.

1. No mapping in a YAML file repeats a key. ``yaml.safe_load`` silently keeps the
   last value, so the composed node tree is inspected instead. This also reads
   multi-document files and custom tags without constructing values. A file that
   cannot be parsed is a violation too.
2. The lists in ``ORDERED_LISTS`` are strictly ascending in code point order
   (``sorted()``), so an equal value (a duplicate registration) is a violation.
   Nothing is rewritten, because PyYAML would drop the comments; the report names
   the entry and where it belongs.

Inside a hook (``PRECOMMIT_ORIGIN``) only the committed repository's staged YAML is
read; otherwise every tracked YAML file of the umbrella and its submodules. The
order is checked only when the declaring file is among them, so a submodule commit
is not blocked by a registry edit in progress.

Wired into ``precommit check`` and CI; run manually with
``just --justfile maintenance/scripts/justfile yaml-keys-check``.
"""

from __future__ import annotations

import argparse
import sys
from bisect import bisect_left
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import yaml

import repo_git

REPO_ROOT = Path(__file__).resolve().parents[3]
YAML_SUFFIXES = (".yaml", ".yml")
MERGE_TAG = "tag:yaml.org,2002:merge"


@dataclass(frozen=True)
class OrderedList:
    section: str
    # Field that orders a list of mappings; None orders a mapping by its keys.
    field: str | None = None


# Only lists of same-kind entries that are looked up by name. See
# maintenance/docs/repo-ssot-pattern.md for what must not be sorted.
ORDERED_LISTS = {
    "registry/repo-tools.yaml": OrderedList("tools"),
    "registry/local-configs.yaml": OrderedList("local_configs", "path"),
}


def _line(node: yaml.Node) -> int:
    return node.start_mark.line + 1


def duplicate_keys(documents: Iterable[yaml.Node | None]) -> list[tuple[int, str]]:
    """``(line, message)`` for every repeated scalar key, in file order."""
    found: list[tuple[int, str]] = []
    seen_nodes: set[int] = set()  # an alias shares its anchor's node, and may be recursive
    stack = [node for node in documents if node is not None]
    while stack:
        node = stack.pop()
        if id(node) in seen_nodes:
            continue
        seen_nodes.add(id(node))
        if isinstance(node, yaml.SequenceNode):
            stack.extend(node.value)
        elif isinstance(node, yaml.MappingNode):
            first: dict[tuple[str, str], int] = {}
            for key, value in node.value:
                stack.extend((key, value))
                if not isinstance(key, yaml.ScalarNode) or key.tag == MERGE_TAG:
                    continue
                identity = (key.tag, key.value)
                if identity in first:
                    found.append(
                        (
                            _line(key),
                            f"duplicate key `{key.value}` (first on line {first[identity]})",
                        )
                    )
                else:
                    first[identity] = _line(key)
    return sorted(found)


def _child(node: yaml.Node | None, name: str) -> yaml.Node | None:
    if not isinstance(node, yaml.MappingNode):
        return None
    return next((value for key, value in node.value if key.value == name), None)


def _ordered_entries(document: yaml.Node | None, spec: OrderedList) -> list[tuple[str, int]]:
    """``(value, line)`` of each entry. Raises ValueError when the shape is not as declared."""
    section = _child(document, spec.section)
    if spec.field is None:
        if not isinstance(section, yaml.MappingNode):
            raise ValueError(f"{spec.section}: must be a mapping")
        nodes = [key for key, _ in section.value]
    else:
        if not isinstance(section, yaml.SequenceNode):
            raise ValueError(f"{spec.section}: must be a list")
        nodes = [_child(item, spec.field) for item in section.value]
    entries: list[tuple[str, int]] = []
    for node in nodes:
        if not isinstance(node, yaml.ScalarNode):
            raise ValueError(f"{spec.section}: each entry needs a scalar {spec.field or 'key'}")
        entries.append((node.value, _line(node)))
    return entries


def _longest_ascending(values: list[str]) -> set[int]:
    """Indexes of a longest strictly ascending subsequence."""
    tails: list[str] = []
    tail_indexes: list[int] = []
    previous: list[int | None] = []
    for index, value in enumerate(values):
        at = bisect_left(tails, value)
        previous.append(tail_indexes[at - 1] if at else None)
        tails[at : at + 1] = [value]
        tail_indexes[at : at + 1] = [index]
    kept: set[int] = set()
    cursor = tail_indexes[-1] if tail_indexes else None
    while cursor is not None:
        kept.add(cursor)
        cursor = previous[cursor]
    return kept


def order_violations(entries: list[tuple[str, int]], section: str) -> list[tuple[int, str]]:
    """``(line, message)`` for the fewest entries to move (or remove) to restore the order."""
    values = [value for value, _ in entries]
    kept = _longest_ascending(values)
    kept_lines = {values[index]: entries[index][1] for index in kept}
    ordered = sorted(set(values))
    found: list[tuple[int, str]] = []
    for index, (value, line) in enumerate(entries):
        if index in kept:
            continue
        if value in kept_lines:
            message = f"`{value}` is also listed on line {kept_lines[value]}"
        else:
            at = bisect_left(ordered, value)
            place = f"right after `{ordered[at - 1]}`" if at else "first"
            message = f"`{value}` is out of order; it belongs {place}"
        found.append((line, f"{section}: {message}"))
    return found


def check_text(content: str | bytes, spec: OrderedList | None = None) -> list[tuple[int, str]]:
    """``(line, message)`` violations of one file. Line 0 means the whole file."""
    try:
        documents = list(yaml.compose_all(content, Loader=yaml.SafeLoader))
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        reason = getattr(exc, "problem", None) or " ".join(str(exc).split())
        return [(mark.line + 1 if mark else 0, f"cannot be parsed: {reason}")]
    found = duplicate_keys(documents)
    if spec is not None:
        try:
            entries = _ordered_entries(documents[0] if documents else None, spec)
        except ValueError as exc:
            found.append((0, str(exc)))
        else:
            # A repeated mapping key is already reported as a duplicate key.
            if spec.field is None:
                first_lines: dict[str, int] = {}
                for value, line in entries:
                    first_lines.setdefault(value, line)
                entries = list(first_lines.items())
            found.extend(order_violations(entries, spec.section))
    return found


def target_files(root: Path) -> list[str]:
    """Umbrella-relative YAML paths to check (see the module docstring)."""
    if repo_git.hook_origin() is None:
        paths = repo_git.tracked_files(root)
    else:
        paths = repo_git.scoped_staged_files(root)
    return sorted({path for path in paths if PurePosixPath(path).suffix in YAML_SUFFIXES})


def check(root: Path) -> list[str]:
    """Return ``path:line: message`` lines."""
    violations: list[str] = []
    for rel in target_files(root):
        path = root / rel
        if not path.is_file():  # in the index but deleted from the working tree
            continue
        for line, message in check_text(path.read_bytes(), ORDERED_LISTS.get(rel)):
            violations.append(f"{rel}:{line}: {message}" if line else f"{rel}: {message}")
    return violations


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    try:
        violations = check(REPO_ROOT)
    except (OSError, RuntimeError) as exc:
        print(f"check_yaml_keys: {exc}", file=sys.stderr)
        return 1
    if not violations:
        return 0
    print("YAML key violations (fix by hand; nothing was rewritten):", file=sys.stderr)
    for line in violations:
        print(f"  {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
