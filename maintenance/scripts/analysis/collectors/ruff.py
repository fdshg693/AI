"""ruff with the analysis profile (``ruff-analysis.toml``).

The file list is passed in chunks to stay under the Windows command-line limit
(about 32K characters); ruff's own directory walk is not used, so excluded and
junctioned paths never reach it.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

from analysis.findings import Finding

CONFIG = Path(__file__).resolve().parents[1] / "ruff-analysis.toml"

# Characters of paths per ruff call; leaves room for the fixed arguments.
CHUNK_CHARS = 24_000

_C901_RE = re.compile(r"^`(?P<symbol>[^`]+)` is too complex \((?P<value>\d+) > \d+\)")
_COUNT_RE = re.compile(r"\((?P<value>\d+) > \d+\)")
_IDENT_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")

# Rules whose location points at the function name.
_FUNCTION_RULES = frozenset({"C901", "PLR0911", "PLR0912", "PLR0913", "PLR0915"})
_UNUSED_RULES = frozenset({"F401", "F811", "F841"})


def category_for(rule: str) -> str:
    if rule.startswith(("C90", "PLR09")):
        return "complexity"
    if rule in _UNUSED_RULES:
        return "unused"
    if rule.startswith("B"):
        return "bug-risk"
    if rule.startswith("SIM"):
        return "simplification"
    if rule.startswith("PERF"):
        return "performance"
    return "lint"


def chunks(paths: list[str], limit: int = CHUNK_CHARS) -> Iterator[list[str]]:
    batch: list[str] = []
    size = 0
    for path in paths:
        if batch and size + len(path) + 1 > limit:
            yield batch
            batch, size = [], 0
        batch.append(path)
        size += len(path) + 1
    if batch:
        yield batch


def _relative(root: Path, filename: str) -> str:
    path = Path(filename)
    if path.is_absolute():
        try:
            path = path.resolve().relative_to(root.resolve())
        except ValueError:
            return path.as_posix()
    return path.as_posix()


def _identifier_at(root: Path, rel: str, row: int, column: int, cache: dict) -> str | None:
    lines = cache.get(rel)
    if lines is None:
        try:
            lines = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            lines = []
        cache[rel] = lines
    if not 1 <= row <= len(lines):
        return None
    match = _IDENT_RE.match(lines[row - 1], max(column - 1, 0))
    return match.group(0) if match else None


def parse(output: str, root: Path) -> list[Finding]:
    """Findings from ``ruff check --output-format json`` output."""
    findings: list[Finding] = []
    sources: dict[str, list[str]] = {}
    for item in json.loads(output or "[]"):
        rule = item.get("code") or "syntax-error"
        message = item.get("message", "")
        rel = _relative(root, item["filename"])
        location = item.get("location") or {}
        row = location.get("row")
        symbol: str | None = None
        value: float | None = None
        if match := _C901_RE.match(message):
            symbol = match["symbol"]
            value = float(match["value"])
        else:
            if rule in _FUNCTION_RULES and (match := _COUNT_RE.search(message)):
                value = float(match["value"])
            if rule in _FUNCTION_RULES and row:
                symbol = _identifier_at(root, rel, row, location.get("column", 1), sources)
        findings.append(
            Finding(
                tool="ruff",
                rule=rule,
                path=rel,
                line=row,
                category=category_for(rule),
                message=message,
                symbol=symbol,
                value=value,
            )
        )
    return findings


def run(root: Path, paths: list[str], config: Path = CONFIG) -> list[Finding]:
    findings: list[Finding] = []
    for batch in chunks(paths):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "ruff",
                "check",
                "--config",
                str(config),
                "--output-format",
                "json",
                "--exit-zero",
                "--no-fix",
                *batch,
            ],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or f"ruff exited {result.returncode}")
        findings.extend(parse(result.stdout, root))
    return findings
