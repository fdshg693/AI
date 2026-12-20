"""vulture: unused Python code, run in-process over every target at once.

vulture only counts uses across files it sees in the same run, so the whole
target list goes into one :meth:`vulture.Vulture.scavenge` call (the CLI would
hit the Windows command-line limit). Names that frameworks or the standard
library call by convention are ignored by name or decorator; the rest of the
known false positives are listed in ``analysis/whitelist/*.py``.

Findings are candidates to check by hand ("要確認"), never to delete blindly.
"""

from __future__ import annotations

from pathlib import Path

from analysis.findings import Finding

MIN_CONFIDENCE = 60

WHITELIST_DIR = Path(__file__).resolve().parents[1] / "whitelist"

# Called by name by a framework, the standard library or a protocol.
IGNORE_NAMES = (
    "do_*",  # http.server handlers
    "handle_*",  # html.parser callbacks
    "visit_*",  # ast.NodeVisitor
    "pytest_*",  # pytest hooks
    "pytestmark",
    "log_message",  # BaseHTTPRequestHandler
    "translate_path",
    "protocol_version",
    "close_connection",
    "daemon_threads",  # socketserver
    "allow_reuse_port",
    "RequestHandlerClass",
    "row_factory",  # sqlite3.Connection
    "isolation_level",
    "model_config",  # pydantic
    "ignore_aliases",  # yaml.Dumper
    "_split_lines",  # argparse.HelpFormatter
    "on_message",  # FastMCP middleware
    "should_exit",  # uvicorn.Server
    "dwSize",  # ctypes.Structure field
    "__getattr__",  # module-level lazy imports
    "__dir__",
)

IGNORE_DECORATORS = (
    "@mcp.tool",
    "@*.tool",
    "@pytest.fixture",
    "@app.*",
    "@*.command",
    "@field_validator",
    "@model_validator",
)


def whitelist_files(directory: Path = WHITELIST_DIR) -> list[Path]:
    return sorted(directory.glob("*.py"))


def _relative(root: Path, filename: Path) -> str:
    path = Path(filename)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()
    return path.as_posix()


def to_findings(items, root: Path, skip: set[str] = frozenset()) -> list[Finding]:
    """Findings from ``Vulture.get_unused_code`` items (``analysis/whitelist`` dropped)."""
    findings: list[Finding] = []
    for item in items:
        path = _relative(root, item.filename)
        if path in skip:
            continue
        findings.append(
            Finding(
                tool="vulture",
                rule=f"unused-{item.typ}",
                path=path,
                line=item.first_lineno,
                category="unused",
                message=f"{item.message} ({item.confidence}% confidence)",
                symbol=item.name,
                value=float(item.confidence),
            )
        )
    return findings


def run(root: Path, paths: list[str], min_confidence: int = MIN_CONFIDENCE) -> list[Finding]:
    import vulture

    whitelist = whitelist_files()
    scanner = vulture.Vulture(
        ignore_names=list(IGNORE_NAMES), ignore_decorators=list(IGNORE_DECORATORS)
    )
    scanner.scavenge([str(root / path) for path in paths] + [str(path) for path in whitelist])
    skip = {_relative(root, path) for path in whitelist}
    return to_findings(scanner.get_unused_code(min_confidence=min_confidence), root, skip)
