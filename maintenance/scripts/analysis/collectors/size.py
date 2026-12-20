"""size: lines per file, and lines and methods per Python class.

Complexity misses a file that is long but made of simple functions, and the
hotspot score sinks one that rarely changes. This collector measures size alone;
the report shows it in its own tables, outside the hotspot ranking.

Lines are physical lines, blank ones and comments included (what an editor
shows). Tests are skipped: they grow by listing cases, which says nothing about
mixed responsibilities. Classes are measured for Python only (stdlib ``ast``);
TS/JS files get a line count.

Every measured file and class lands in ``<out>/sizes.json``; only those over the
thresholds become findings. The thresholds pick what is worth reading, they are
not a rule a file can break.
"""

from __future__ import annotations

import ast
import json
import warnings
from dataclasses import asdict, dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from analysis.findings import Finding

# A file with more lines than this becomes a finding.
FILE_LINES_THRESHOLD = 500
# A class with at least this many lines becomes a finding.
CLASS_LINES_THRESHOLD = 300

SIZES_FILE = "sizes.json"

TEST_DIRS = frozenset({"tests", "__tests__"})
TEST_NAMES = ("test_*.py", "*_test.py", "conftest.py", "*.test.*", "*.spec.*")


@dataclass(frozen=True)
class FileSize:
    path: str
    lines: int


@dataclass(frozen=True)
class ClassSize:
    path: str
    # Dotted for a nested class (``Outer.Inner``).
    name: str
    line: int
    lines: int
    # Functions defined directly in the class body.
    methods: int


@dataclass(frozen=True)
class Sizes:
    files: list[FileSize]
    classes: list[ClassSize]


def is_test(path: str) -> bool:
    parts = PurePosixPath(path)
    return not TEST_DIRS.isdisjoint(parts.parts[:-1]) or any(
        fnmatchcase(parts.name, pattern) for pattern in TEST_NAMES
    )


def measure_classes(path: str, source: bytes) -> list[ClassSize]:
    """Every class in the file, nested ones too; none when it does not parse."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # invalid escapes and the like in the target
            tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return []
    classes: list[ClassSize] = []

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if not isinstance(child, ast.ClassDef):
                visit(child, prefix)
                continue
            name = prefix + child.name
            classes.append(
                ClassSize(
                    path=path,
                    name=name,
                    line=child.lineno,
                    lines=(child.end_lineno or child.lineno) - child.lineno + 1,
                    methods=sum(
                        isinstance(item, ast.FunctionDef | ast.AsyncFunctionDef)
                        for item in child.body
                    ),
                )
            )
            visit(child, f"{name}.")

    visit(tree, "")
    return classes


def measure(root: Path, python: list[str], ts: list[str]) -> Sizes:
    files: list[FileSize] = []
    classes: list[ClassSize] = []
    for path in [*python, *ts]:
        if is_test(path):
            continue
        source = (root / path).read_bytes()
        files.append(FileSize(path, len(source.splitlines())))
        if path.endswith(".py"):
            classes += measure_classes(path, source)
    return Sizes(files, classes)


def large_files(sizes: Sizes) -> list[FileSize]:
    """Files over the threshold, largest first."""
    found = [item for item in sizes.files if item.lines > FILE_LINES_THRESHOLD]
    return sorted(found, key=lambda item: (-item.lines, item.path))


def large_classes(sizes: Sizes) -> list[ClassSize]:
    """Classes at or over the threshold, largest first."""
    found = [item for item in sizes.classes if item.lines >= CLASS_LINES_THRESHOLD]
    return sorted(found, key=lambda item: (-item.lines, item.path, item.line))


def to_findings(sizes: Sizes) -> list[Finding]:
    findings = [
        Finding(
            tool="size",
            rule="large-file",
            path=item.path,
            line=None,
            category="size",
            message=f"{item.lines} lines > {FILE_LINES_THRESHOLD}",
            value=float(item.lines),
        )
        for item in large_files(sizes)
    ]
    findings += [
        Finding(
            tool="size",
            rule="large-class",
            path=item.path,
            line=item.line,
            category="size",
            message=f"{item.lines} lines >= {CLASS_LINES_THRESHOLD} ({item.methods} methods)",
            symbol=item.name,
            value=float(item.lines),
        )
        for item in large_classes(sizes)
    ]
    return findings


def write_sizes(sizes: Sizes, out_dir: Path) -> Path:
    path = out_dir / SIZES_FILE
    path.write_text(json.dumps(asdict(sizes), ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def load_sizes(out_dir: Path) -> Sizes | None:
    """What the last run measured; None when the collector has not run."""
    path = out_dir / SIZES_FILE
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return Sizes(
        files=[FileSize(**item) for item in data["files"]],
        classes=[ClassSize(**item) for item in data["classes"]],
    )


def run(root: Path, python: list[str], ts: list[str], out_dir: Path) -> list[Finding]:
    sizes = measure(root, python, ts)
    write_sizes(sizes, out_dir)
    return to_findings(sizes)
