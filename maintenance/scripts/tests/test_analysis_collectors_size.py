from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis.collectors import size  # noqa: E402


def _class(name: str, lines: int) -> str:
    return f"class {name}:\n" + "    x = 1\n" * (lines - 1)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("pkg/tests/helper.py", True),
        ("web/__tests__/x.ts", True),
        ("pkg/test_a.py", True),
        ("pkg/a_test.py", True),
        ("pkg/conftest.py", True),
        ("web/a.test.ts", True),
        ("web/a.spec.tsx", True),
        ("pkg/latests.py", False),
        ("pkg/latests/a.py", False),
        ("pkg/contest.py", False),
        ("pkg/tests.py", False),
        ("web/spec.ts", False),
    ],
)
def test_is_test(path: str, expected: bool) -> None:
    assert size.is_test(path) is expected


def test_thresholds_and_order(tmp_path: Path) -> None:
    (tmp_path / "at.py").write_text("\n" * 500, encoding="utf-8")
    # Blank lines and comments count, and so does a last line without a newline.
    (tmp_path / "over.py").write_text("# c\n" + "\n" * 499 + "x = 1", encoding="utf-8")
    (tmp_path / "long.ts").write_text("//\n" * 700, encoding="utf-8")
    (tmp_path / "test_long.py").write_text("\n" * 900, encoding="utf-8")
    (tmp_path / "classes.py").write_text(_class("Under", 299) + _class("At", 300), encoding="utf-8")
    python = ["at.py", "classes.py", "over.py", "test_long.py"]
    findings = size.run(tmp_path, python, ["long.ts"], tmp_path)
    assert [(f.rule, f.path, f.line, f.symbol, f.value) for f in findings] == [
        ("large-file", "long.ts", None, None, 700.0),
        ("large-file", "classes.py", None, None, 599.0),
        ("large-file", "over.py", None, None, 501.0),
        ("large-class", "classes.py", 300, "At", 300.0),
    ]
    assert {f.category for f in findings} == {"size"}


def test_nested_classes_are_measured_separately() -> None:
    source = b"""class Outer:
    def a(self): ...
    async def b(self): ...

    class Inner:
        def c(self): ...


def make():
    class Local:
        pass
"""
    found = size.measure_classes("a.py", source)
    assert [(c.name, c.line, c.lines, c.methods) for c in found] == [
        ("Outer", 1, 6, 2),
        ("Outer.Inner", 5, 2, 1),
        ("Local", 10, 2, 0),
    ]


@pytest.mark.parametrize("broken", [b"class A(:\n", b"x = 1\0\n"])
def test_unparsable_file_keeps_its_line_count(tmp_path: Path, broken: bytes) -> None:
    (tmp_path / "broken.py").write_bytes(broken + b"\n" * 600)
    (tmp_path / "ok.py").write_text(_class("Ok", 300), encoding="utf-8")
    findings = size.run(tmp_path, ["broken.py", "ok.py"], [], tmp_path)
    assert [(f.rule, f.path) for f in findings] == [
        ("large-file", "broken.py"),
        ("large-class", "ok.py"),
    ]


def test_sizes_round_trip(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("class A:\n    def f(self): ...\n", encoding="utf-8")
    sizes = size.measure(tmp_path, ["a.py"], [])
    size.write_sizes(sizes, tmp_path)
    assert size.load_sizes(tmp_path) == sizes
    assert size.load_sizes(tmp_path / "missing") is None
