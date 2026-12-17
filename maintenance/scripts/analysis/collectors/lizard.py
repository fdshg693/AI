"""lizard: per-function complexity for Python and TS/JS in one run.

The target list goes in through ``-f`` (a file), not argv, to stay under the
Windows command-line limit. Every function lands in ``<out>/functions.json``
(the hotspot score reads it); only functions over :data:`COGNITIVE_THRESHOLD`
become findings.

About half of the TS functions are named ``(anonymous)`` (arrow functions), so
a function is identified by ``path:start``; the name is informational.
"""

from __future__ import annotations

import csv
import io
import json
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from analysis.findings import Finding

# Cognitive complexity above this becomes a finding (Step1: 342 Python functions).
COGNITIVE_THRESHOLD = 15

FUNCTIONS_FILE = "functions.json"

# Column order of ``lizard --csv`` (no header row); ``-Ecognitive`` appends the last one.
_COLUMNS = (
    "nloc",
    "ccn",
    "token",
    "params",
    "length",
    "location",
    "file",
    "function",
    "long_name",
    "start",
    "end",
    "cognitive",
)


@dataclass(frozen=True)
class FunctionMetrics:
    path: str
    name: str
    start: int
    end: int
    nloc: int
    ccn: int
    cognitive: int
    params: int


def parse(output: str) -> list[FunctionMetrics]:
    """Functions from ``lizard -Ecognitive --csv`` output."""
    functions: list[FunctionMetrics] = []
    for row in csv.reader(io.StringIO(output)):
        if len(row) < len(_COLUMNS):
            continue
        record = dict(zip(_COLUMNS, row, strict=False))
        try:
            functions.append(
                FunctionMetrics(
                    path=Path(record["file"]).as_posix().removeprefix("./"),
                    name=record["function"],
                    start=int(record["start"]),
                    end=int(record["end"]),
                    nloc=int(record["nloc"]),
                    ccn=int(record["ccn"]),
                    cognitive=int(record["cognitive"]),
                    params=int(record["params"]),
                )
            )
        except ValueError:
            continue  # a stray non-CSV line (warning) from lizard
    return functions


def to_findings(
    functions: list[FunctionMetrics], threshold: int = COGNITIVE_THRESHOLD
) -> list[Finding]:
    return [
        Finding(
            tool="lizard",
            rule="cognitive-complexity",
            path=function.path,
            line=function.start,
            category="complexity",
            message=(
                f"cognitive complexity {function.cognitive} > {threshold} "
                f"(CCN {function.ccn}, {function.nloc} NLOC)"
            ),
            symbol=function.name,
            value=float(function.cognitive),
        )
        for function in functions
        if function.cognitive > threshold
    ]


def write_functions(functions: list[FunctionMetrics], out_dir: Path) -> Path:
    path = out_dir / FUNCTIONS_FILE
    path.write_text(
        json.dumps([asdict(function) for function in functions], ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return path


def load_functions(out_dir: Path) -> list[FunctionMetrics]:
    path = out_dir / FUNCTIONS_FILE
    if not path.is_file():
        return []
    return [FunctionMetrics(**item) for item in json.loads(path.read_text(encoding="utf-8"))]


def run(root: Path, paths: list[str], out_dir: Path) -> list[Finding]:
    list_file = out_dir / "lizard-targets.txt"
    list_file.write_text("".join(f"{path}\n" for path in paths), encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "lizard", "-Ecognitive", "--csv", "-f", str(list_file)],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    # lizard exits 1 when a function exceeds its own warning thresholds.
    if result.returncode not in (0, 1) or (result.returncode and not result.stdout):
        raise RuntimeError(result.stderr.strip() or f"lizard exited {result.returncode}")
    functions = parse(result.stdout)
    if paths and not functions:
        raise RuntimeError("lizard reported no functions: " + result.stderr.strip()[:500])
    write_functions(functions, out_dir)
    return to_findings(functions)
