"""knip: unused files, exports and dependencies of the TS/JS packages.

The pinned knip from the root ``package.json`` runs through ``pnpm exec`` with a
config kept outside the packages (``analysis/ts-config``), passed by absolute
path, so no package carries a knip file:

- the pnpm workspace members: one run from the umbrella root in workspace mode
  (``ts-config/knip.json``)
- tracked ``package.json`` folders outside the workspace (``mcps/dynamic_prompt/
  admin-web`` and the like): one ``-D <dir>`` run each
  (``ts-config/knip-package.json``)

TS/JS outside any package (skill scripts, ``.claude/workflows``) has no entry
point to start from and is not covered; lizard and jscpd still see it.

knip takes globs, not a file list, so it honours ``.gitignore`` and skips
``node_modules`` by itself. A standalone package without ``node_modules`` is
still analysed, but its dependency issues (missing binaries and the like) are
dropped: without the installed packages they are noise.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

import repo_git

from analysis.findings import Finding
from analysis.targets import is_excluded

CONFIG_DIR = Path(__file__).resolve().parents[1] / "ts-config"
WORKSPACE_CONFIG = CONFIG_DIR / "knip.json"
PACKAGE_CONFIG = CONFIG_DIR / "knip-package.json"

# Standalone packages that are samples, not code anyone runs (fnmatch, `*` matches `/`).
SKIP_PACKAGES: tuple[str, ...] = ("agent-compat/formats/*",)

# Exports knip cannot see being used (loaded by name at run time). Still reported,
# with a note, because some of them may really be unused.
DYNAMIC_EXPORTS: tuple[str, ...] = ("tools/llm/aim2/src/providers/*",)

# knip issue type -> (rule, category). Types not listed fall back to (type, "lint").
ISSUE_TYPES: dict[str, tuple[str, str]] = {
    "files": ("unused-file", "unused"),
    "exports": ("unused-export", "unused"),
    "types": ("unused-type", "unused"),
    "nsExports": ("unused-export", "unused"),
    "nsTypes": ("unused-type", "unused"),
    "enumMembers": ("unused-enum-member", "unused"),
    "namespaceMembers": ("unused-namespace-member", "unused"),
    "classMembers": ("unused-class-member", "unused"),
    "dependencies": ("unused-dependency", "unused"),
    "devDependencies": ("unused-dependency", "unused"),
    "optionalPeerDependencies": ("unused-dependency", "unused"),
    "unlisted": ("unlisted-dependency", "dependency"),
    "binaries": ("unlisted-binary", "dependency"),
    "unresolved": ("unresolved-import", "dependency"),
    "duplicates": ("duplicate-export", "simplification"),
}

# Issue types that depend on the package's node_modules being installed.
INSTALL_DEPENDENT = frozenset(
    {"dependencies", "devDependencies", "optionalPeerDependencies", "unlisted", "binaries"}
)


def workspace_packages(root: Path) -> list[str]:
    """Package folders listed under ``packages:`` in ``pnpm-workspace.yaml``.

    Only plain paths are supported (no globs), which is all the file uses.
    """
    path = root / "pnpm-workspace.yaml"
    if not path.is_file():
        return []
    packages: list[str] = []
    in_packages = False
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line:
            continue
        if not line.startswith((" ", "\t", "-")):
            in_packages = line == "packages:"
            continue
        item = line.strip()
        if in_packages and item.startswith("-"):
            packages.append(item[1:].strip().strip("\"'").rstrip("/"))
    return packages


def standalone_packages(tracked: list[str], workspace: list[str]) -> list[str]:
    """Folders of tracked ``package.json`` files outside the root and the workspace."""
    members = set(workspace)
    found: set[str] = set()
    for path in tracked:
        pure = PurePosixPath(path)
        if pure.name != "package.json" or "node_modules" in pure.parts:
            continue
        folder = pure.parent.as_posix()
        if folder == "." or folder in members:
            continue
        if is_excluded(path) or any(fnmatchcase(path, pattern) for pattern in SKIP_PACKAGES):
            continue
        found.add(folder)
    return sorted(found)


def _join(prefix: str, path: str) -> str:
    if prefix in ("", "."):
        return PurePosixPath(path).as_posix()
    return (PurePosixPath(prefix) / path).as_posix()


def parse(report: dict, prefix: str = ".", *, installed: bool = True) -> list[Finding]:
    """Findings from knip's JSON reporter.

    ``prefix`` is the folder knip ran in, relative to the umbrella (paths in the
    report are relative to it). With ``installed=False`` the issue types that
    need ``node_modules`` are dropped.
    """
    findings: list[Finding] = []
    for issue in report.get("issues", []):
        file_path = _join(prefix, issue["file"])
        dynamic = any(fnmatchcase(file_path, pattern) for pattern in DYNAMIC_EXPORTS)
        for kind, items in issue.items():
            if not isinstance(items, list) or not items:
                continue
            if not installed and kind in INSTALL_DEPENDENT:
                continue
            rule, category = ISSUE_TYPES.get(kind, (kind, "lint"))
            for item in items:
                name = item.get("name") if isinstance(item, dict) else str(item)
                if kind == "files":
                    findings.append(
                        Finding(
                            tool="knip",
                            rule=rule,
                            path=file_path,
                            line=None,
                            category=category,
                            message="file is not reachable from any entry point",
                        )
                    )
                    continue
                message = f"{kind}: {name}"
                if dynamic and kind in ("exports", "types"):
                    message += " (may be loaded by name at run time; check before removing)"
                findings.append(
                    Finding(
                        tool="knip",
                        rule=rule,
                        path=file_path,
                        line=item.get("line") if isinstance(item, dict) else None,
                        category=category,
                        message=message,
                        symbol=name,
                    )
                )
    return findings


def _run_knip(pnpm: str, root: Path, config: Path, directory: str | None) -> dict:
    command = [pnpm, "exec", "knip", "-c", str(config), "--no-progress", "--no-exit-code"]
    if directory is not None:
        command += ["-D", str(root / directory)]
    command += ["--reporter", "json"]
    result = subprocess.run(
        command,
        cwd=root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0 or not result.stdout.strip():
        detail = (result.stderr or result.stdout).strip()[-500:]
        where = directory or "workspace"
        raise RuntimeError(f"knip ({where}): {detail or f'exited {result.returncode}'}")
    return json.loads(result.stdout)


def run(root: Path) -> list[Finding]:
    pnpm = shutil.which("pnpm")
    if pnpm is None:
        raise RuntimeError("pnpm not found (knip runs through `pnpm exec`)")
    findings = parse(_run_knip(pnpm, root, WORKSPACE_CONFIG, None))
    workspace = workspace_packages(root)
    for folder in standalone_packages(repo_git.tracked_files(root), workspace):
        if not (root / folder).is_dir():
            continue
        installed = (root / folder / "node_modules").is_dir()
        if not installed:
            print(
                f"knip: {folder} has no node_modules; dependency checks skipped "
                f"(run `pnpm install` there to include them)",
                file=sys.stderr,
            )
        report = _run_knip(pnpm, root, PACKAGE_CONFIG, folder)
        findings += parse(report, folder, installed=installed)
    return findings
