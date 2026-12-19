from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import imports  # noqa: E402


class FakeGraph:
    """The part of grimp's ImportGraph that find_cycles uses."""

    def __init__(self, edges: dict[str, set[str]]) -> None:
        self.edges = edges
        self.modules = set(edges) | {m for targets in edges.values() for m in targets}

    def find_modules_directly_imported_by(self, module: str) -> set[str]:
        return self.edges.get(module, set())

    def find_shortest_chain(self, importer: str, imported: str):
        queue, previous = [importer], {importer: None}
        while queue:
            current = queue.pop(0)
            if current == imported:
                chain = []
                while current is not None:
                    chain.append(current)
                    current = previous[current]
                return tuple(reversed(chain))
            for nxt in sorted(self.edges.get(current, set())):
                if nxt not in previous:
                    previous[nxt] = current
                    queue.append(nxt)
        return None

    def get_import_details(self, importer: str, imported: str):
        return [{"line_number": 7}, {"line_number": 3}]


def test_find_cycles_reports_each_pair_once() -> None:
    graph = FakeGraph(
        {
            "p.a": {"p.b"},
            "p.b": {"p.c"},
            "p.c": {"p.a"},
            "p.d": {"p.a"},
        }
    )
    cycles = imports.find_cycles(graph)
    pairs = {frozenset((c.importer, c.imported)) for c in cycles}
    assert pairs == {
        frozenset({"p.a", "p.b"}),
        frozenset({"p.b", "p.c"}),
        frozenset({"p.c", "p.a"}),
    }
    assert all(c.line == 3 for c in cycles)
    first = next(c for c in cycles if c.importer == "p.a")
    assert first.chain == ("p.b", "p.c", "p.a")


def test_to_findings_uses_module_file(tmp_path: Path) -> None:
    cycle = imports.Cycle("p.a", "p.b", 3, ("p.b", "p.a"))
    findings = imports.to_findings(
        [cycle], tmp_path, locate=lambda module: tmp_path / "src" / "p" / "a.py"
    )
    assert (findings[0].path, findings[0].line, findings[0].category) == (
        "src/p/a.py",
        3,
        "dependency",
    )
    missing = imports.to_findings([cycle], tmp_path, locate=lambda module: None)
    assert missing[0].path == "p.a"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


BUILD = '[build-system]\nrequires = ["setuptools"]\n'


def test_member_packages(tmp_path: Path) -> None:
    write(
        tmp_path / "declared/pyproject.toml",
        BUILD + '[tool.setuptools]\npackages = ["x_core", "x_core.sub"]\n',
    )
    write(
        tmp_path / "hatch/pyproject.toml",
        BUILD + '[tool.hatch.build.targets.wheel]\npackages = ["src/memo"]\n',
    )
    write(tmp_path / "found/pyproject.toml", BUILD)
    write(tmp_path / "found/src/pkg/__init__.py", "")
    write(tmp_path / "found/tests/__init__.py", "")
    write(tmp_path / "plain/pyproject.toml", '[project]\nname = "plain"\n')
    write(tmp_path / "plain/scripts/__init__.py", "")

    assert imports.member_packages(tmp_path / "declared") == ["x_core"]
    assert imports.member_packages(tmp_path / "hatch") == ["memo"]
    assert imports.member_packages(tmp_path / "found") == ["pkg"]
    assert imports.member_packages(tmp_path / "plain") == []
