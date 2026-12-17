"""grimp: import cycles inside each uv workspace member's packages.

Every member is installed (editable) in the umbrella ``.venv``, so grimp builds
the graph by import name. Import names come from the member's
``pyproject.toml`` (setuptools ``packages``, hatch ``packages``) or, failing
that, the top-level folders with an ``__init__.py`` in the member or its
``src/``. ``TYPE_CHECKING`` imports are left out.

A cycle is reported once per pair of modules where one imports the other
directly and the other reaches back. Members depend on each other in only a
few places and never in a loop, and code outside the members (skill scripts,
``maintenance/scripts``) is not a package, so neither is covered here.
"""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from analysis.findings import Finding


@dataclass(frozen=True)
class Cycle:
    importer: str
    imported: str
    line: int | None
    # Modules from ``imported`` back to ``importer``.
    chain: tuple[str, ...]


def workspace_members(root: Path) -> list[str]:
    data = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    return list(data.get("tool", {}).get("uv", {}).get("workspace", {}).get("members", []))


def _declared_packages(data: dict) -> list[str]:
    tool = data.get("tool", {})
    names: list[str] = []
    setuptools = tool.get("setuptools", {}).get("packages")
    if isinstance(setuptools, list):
        names += [name for name in setuptools if "." not in name]
    wheel = tool.get("hatch", {}).get("build", {}).get("targets", {}).get("wheel", {})
    names += [PurePosixPath(item).name for item in wheel.get("packages", [])]
    return names


def _folder_packages(member_dir: Path) -> list[str]:
    names: list[str] = []
    for base in (member_dir, member_dir / "src"):
        if not base.is_dir():
            continue
        for init in sorted(base.glob("*/__init__.py")):
            name = init.parent.name
            if name != "tests" and name.isidentifier():
                names.append(name)
    return names


def member_packages(member_dir: Path) -> list[str]:
    """Import names of the packages a member ships (declared, else found on disk).

    A member without ``[build-system]`` is a plain uv project that installs
    nothing, so it has no packages.
    """
    data = tomllib.loads((member_dir / "pyproject.toml").read_text(encoding="utf-8"))
    if "build-system" not in data:
        return []
    names = _declared_packages(data) or _folder_packages(member_dir)
    return list(dict.fromkeys(names))


def module_file(module: str) -> Path | None:
    """The module's file, or the folder of a namespace package (no ``__init__.py``)."""
    try:
        spec = importlib.util.find_spec(module)
    except (ImportError, ValueError):
        return None
    if spec is None:
        return None
    if spec.origin:
        return Path(spec.origin)
    locations = list(spec.submodule_search_locations or [])
    return Path(locations[0]) if locations else None


def _installed_from(package: str, member_dir: Path) -> bool:
    path = module_file(package)
    return path is not None and member_dir.resolve() in path.resolve().parents


def find_cycles(graph) -> list[Cycle]:
    """Pairs (a, b) with a direct import a -> b and a chain b -> ... -> a, each pair once."""
    cycles: list[Cycle] = []
    seen: set[frozenset[str]] = set()
    for importer in sorted(graph.modules):
        for imported in sorted(graph.find_modules_directly_imported_by(importer)):
            pair = frozenset((importer, imported))
            if importer == imported or pair in seen:
                continue
            chain = graph.find_shortest_chain(importer=imported, imported=importer)
            if not chain:
                continue
            seen.add(pair)
            details = graph.get_import_details(importer=importer, imported=imported)
            line = min((detail["line_number"] for detail in details), default=None)
            cycles.append(Cycle(importer, imported, line, tuple(chain)))
    return cycles


def to_findings(cycles: list[Cycle], root: Path, locate=module_file) -> list[Finding]:
    findings: list[Finding] = []
    for cycle in cycles:
        path = locate(cycle.importer)
        rel = cycle.importer
        if path is not None:
            try:
                rel = path.resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                rel = path.as_posix()
        findings.append(
            Finding(
                tool="grimp",
                rule="import-cycle",
                path=rel,
                line=cycle.line,
                category="dependency",
                message=(
                    f"import cycle: {cycle.importer} -> {cycle.imported} -> ... -> "
                    f"{cycle.importer} (via {' -> '.join(cycle.chain)})"
                ),
                symbol=cycle.importer,
                value=float(len(cycle.chain)),
            )
        )
    return findings


def run(root: Path) -> list[Finding]:
    import grimp

    findings: list[Finding] = []
    missing: list[str] = []
    for member in workspace_members(root):
        member_dir = root / member
        if not (member_dir / "pyproject.toml").is_file():
            continue  # submodule not checked out
        for package in member_packages(member_dir):
            if not _installed_from(package, member_dir):
                missing.append(f"{member}:{package}")
                continue
            graph = grimp.build_graph(package, cache_dir=None, exclude_type_checking_imports=True)
            findings.extend(to_findings(find_cycles(graph), root))
    if missing:
        # A member left out of `uv sync` (or a new layout) must not pass silently.
        print(f"imports: not importable, skipped: {', '.join(missing)}", file=sys.stderr)
    return findings
