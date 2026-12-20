"""jscpd: copy-paste clones across Python and TS/JS in one run.

The pinned jscpd from the root ``package.json`` runs through ``pnpm exec``. The
file list goes into a generated config file as absolute paths (relative ones
are resolved against the config file's folder), not argv, to stay under the
Windows command-line limit.

Tests, templates and plan samples are left out: they repeat on purpose. Each
clone becomes two findings, one per side, so both files carry the evidence.
Clones between two distribution units (``unit_of``: a skill, a package with its
own manifest, a Kilo plugin file) are reported as ``intentional-copy``: each
unit is installed on its own, so shared helpers are copied into each one.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

from analysis.findings import Finding

MIN_TOKENS = 100

# fnmatch patterns over umbrella-relative paths (`*` also matches `/`).
SKIP_PATTERNS: tuple[str, ...] = (
    "*/tests/*",
    "tests/*",
    "*/test_*.py",
    "test_*.py",
    "*_test.py",
    "*/conftest.py",
    "*.test.*",
    "*.spec.*",
    "templates/*",
    "plans/references/*",
)

_SKILL_RE = re.compile(
    r"^((?:skills/plugins/[^/]+|[^/]+/_plugin/[^/]+|[^/]+/\.claude|\.claude)/skills/[^/]+)/"
)

# Installed as one file each, with no bundler to inline a shared module.
SINGLE_FILE_PATTERNS: tuple[str, ...] = (
    "agent-compat/hooks/agent-tooling/agent_tooling/adapters/kilo/*.ts",
)

MANIFESTS = ("pyproject.toml", "package.json")


def is_skipped(path: str) -> bool:
    return any(fnmatchcase(path, pattern) for pattern in SKIP_PATTERNS)


def skill_of(path: str) -> str | None:
    match = _SKILL_RE.match(path)
    return match.group(1) if match else None


def package_of(path: str, root: Path) -> str | None:
    """The nearest folder below ``root`` with its own manifest (the umbrella's does not count)."""
    for parent in PurePosixPath(path).parents:
        if parent == PurePosixPath("."):
            return None
        if any((root / parent / name).is_file() for name in MANIFESTS):
            return parent.as_posix()
    return None


def unit_of(path: str, root: Path) -> str | None:
    """What ``path`` is installed with; ``None`` when it is not distributed by itself."""
    if any(fnmatchcase(path, pattern) for pattern in SINGLE_FILE_PATTERNS):
        return path
    return skill_of(path) or package_of(path, root)


def is_intentional_copy(first: str, second: str, root: Path) -> bool:
    a, b = unit_of(first, root), unit_of(second, root)
    if a == b:
        return False
    # A skill cannot import anything outside its folder, distributed or not.
    if skill_of(first) or skill_of(second):
        return True
    return a is not None and b is not None


def _relative(root: Path, name: str) -> str:
    path = Path(name)
    if path.is_absolute():
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()
    return PurePosixPath(path.as_posix()).as_posix().removeprefix("./")


def parse(report: dict, root: Path) -> list[Finding]:
    """Findings from jscpd's ``jscpd-report.json``."""
    findings: list[Finding] = []
    for clone in report.get("duplicates", []):
        first, second = clone["firstFile"], clone["secondFile"]
        first_path, second_path = _relative(root, first["name"]), _relative(root, second["name"])
        intentional = is_intentional_copy(first_path, second_path, root)
        lines = clone.get("lines")
        for this, this_path, other, other_path in (
            (first, first_path, second, second_path),
            (second, second_path, first, first_path),
        ):
            findings.append(
                Finding(
                    tool="jscpd",
                    rule="intentional-copy" if intentional else "clone",
                    path=this_path,
                    line=this.get("start"),
                    category="intentional-copy" if intentional else "duplication",
                    message=(
                        f"{lines} lines ({clone.get('tokens')} tokens) duplicated "
                        f"with {other_path}:{other.get('start')}-{other.get('end')}"
                    ),
                    value=float(lines) if lines is not None else None,
                )
            )
    return findings


def write_config(root: Path, paths: list[str], work_dir: Path) -> Path:
    work_dir.mkdir(parents=True, exist_ok=True)
    config = {
        "path": [str((root / path).resolve()) for path in paths],
        "minTokens": MIN_TOKENS,
        "reporters": ["json"],
        "output": str(work_dir),
        "absolute": True,
        "silent": True,
        "gitignore": False,
    }
    path = work_dir / "jscpd.config.json"
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def run(root: Path, paths: list[str], out_dir: Path) -> list[Finding]:
    pnpm = shutil.which("pnpm")
    if pnpm is None:
        raise RuntimeError("pnpm not found (jscpd runs through `pnpm exec`)")
    work_dir = out_dir / "jscpd"
    selected = [path for path in paths if not is_skipped(path)]
    config = write_config(root, selected, work_dir)
    report_path = work_dir / "jscpd-report.json"
    report_path.unlink(missing_ok=True)
    result = subprocess.run(
        [pnpm, "exec", "jscpd", "--config", str(config)],
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0 or not report_path.is_file():
        detail = (result.stderr or result.stdout).strip()[-500:]
        raise RuntimeError(detail or f"jscpd exited {result.returncode}")
    return parse(json.loads(report_path.read_text(encoding="utf-8")), root)
