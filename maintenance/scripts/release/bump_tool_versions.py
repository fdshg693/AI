"""Bump manifest versions for registered repo-tools.yaml CLI tools.

For each first-class tool registered in ``repo-tools.yaml``, checks whether any
of the given paths (default: currently staged files) live under that tool's
folder. If so, and the tool's manifest version still matches ``HEAD``, bumps
its patch version exactly once and stages the manifest file.

Version storage stays in each tool's own manifest:
- Python tools: ``pyproject.toml`` -> ``[project].version`` via ``uv version``
- Node tools: ``package.json`` -> ``version`` via ``pnpm version``
  (``--no-git-checks`` so lefthook can bump during a dirty pre-commit tree)

The decision compares the version in ``HEAD`` with the version in the index;
the working tree is not consulted. If they already differ (for example a staged
manual minor/major bump), the script respects that explicit change and skips
the auto bump. New manifests added in the current commit are also skipped after
their initial version is set.

Nothing is written when a manifest that needs a bump has unstaged changes
(``git add`` would commit them) or when the hook runs on a temporary index
(``git commit -- <path>``, whose staged bump never reaches the real index).
If a bump or the ``git add`` fails, the manifests are restored byte for byte.

Inside ``precommit`` only the origin repository's staged files are read
(``repo_git.scoped_staged_files``), so only tools in that repository are bumped.

Run standalone via ``just --justfile maintenance/scripts/justfile tool-version-bump``
or let lefthook pass the staged file list.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
REPO_TOOLS_YAML_PATH = REPO_ROOT / "registry" / "repo-tools.yaml"


class ToolVersionError(RuntimeError):
    """Raised when a registered tool's manifest cannot be processed safely."""


@dataclass(frozen=True)
class RegisteredTool:
    key: str
    path: str


@dataclass(frozen=True)
class ToolManifest:
    tool: RegisteredTool
    kind: Literal["python", "node"]
    manifest_path: Path
    manifest_rel_posix: str
    version: str


def load_registered_tools() -> list[RegisteredTool]:
    data = yaml.safe_load(REPO_TOOLS_YAML_PATH.read_text(encoding="utf-8"))
    return [RegisteredTool(key=key, path=value["path"]) for key, value in data["tools"].items()]


def parse_pyproject_version(text: str) -> str | None:
    try:
        data = tomllib.loads(text)
    except tomllib.TOMLDecodeError:
        return None
    project = data.get("project")
    if not isinstance(project, dict):
        return None
    version = project.get("version")
    if version is None:
        return None
    value = str(version).strip()
    return value or None


def parse_package_json_version(text: str) -> str | None:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return None
    version = data.get("version")
    if version is None:
        return None
    value = str(version).strip()
    return value or None


def _manifest_candidates(tool: RegisteredTool) -> list[ToolManifest]:
    tool_dir = REPO_ROOT / tool.path
    candidates: list[ToolManifest] = []

    pyproject = tool_dir / "pyproject.toml"
    if pyproject.is_file():
        version = parse_pyproject_version(pyproject.read_text(encoding="utf-8"))
        if version is None:
            raise ToolVersionError(
                f"{tool.key}: {tool.path}/pyproject.toml has no [project].version"
            )
        candidates.append(
            ToolManifest(
                tool=tool,
                kind="python",
                manifest_path=pyproject,
                manifest_rel_posix=pyproject.relative_to(REPO_ROOT).as_posix(),
                version=version,
            )
        )

    package_json = tool_dir / "package.json"
    if package_json.is_file():
        version = parse_package_json_version(package_json.read_text(encoding="utf-8"))
        if version is None:
            raise ToolVersionError(f"{tool.key}: {tool.path}/package.json has no version")
        candidates.append(
            ToolManifest(
                tool=tool,
                kind="node",
                manifest_path=package_json,
                manifest_rel_posix=package_json.relative_to(REPO_ROOT).as_posix(),
                version=version,
            )
        )

    return candidates


def resolve_manifest(tool: RegisteredTool) -> ToolManifest:
    candidates = _manifest_candidates(tool)
    if not candidates:
        raise ToolVersionError(
            f"{tool.key}: expected exactly one manifest at {tool.path}/pyproject.toml "
            f"or {tool.path}/package.json, found none"
        )
    if len(candidates) > 1:
        names = ", ".join(candidate.manifest_rel_posix for candidate in candidates)
        raise ToolVersionError(
            f"{tool.key}: expected exactly one versioned manifest under {tool.path}, found {names}"
        )
    return candidates[0]


def staged_files() -> list[str]:
    try:
        return repo_git.scoped_staged_files(REPO_ROOT)
    except RuntimeError as exc:
        raise ToolVersionError(f"cannot read staged files: {exc}") from exc


def _git_show(rev: str, rel_posix_path: str) -> str | None:
    return repo_git.show(REPO_ROOT, rev, rel_posix_path)


def _parse_version(manifest: ToolManifest, text: str) -> str | None:
    if manifest.kind == "python":
        return parse_pyproject_version(text)
    return parse_package_json_version(text)


def head_version(manifest: ToolManifest) -> str | None:
    head_text = _git_show("HEAD", manifest.manifest_rel_posix)
    return None if head_text is None else _parse_version(manifest, head_text)


def index_version(manifest: ToolManifest) -> str | None:
    index_text = _git_show("", manifest.manifest_rel_posix)
    return None if index_text is None else _parse_version(manifest, index_text)


def tool_changed(tool_path: str, changed_posix: list[str]) -> bool:
    prefix = f"{tool_path}/"
    return any(path == tool_path or path.startswith(prefix) for path in changed_posix)


def should_bump(manifest: ToolManifest) -> bool:
    previous = head_version(manifest)
    if previous is None:
        return False
    staged = index_version(manifest)
    if staged is None:
        raise ToolVersionError(f"{manifest.manifest_rel_posix}: no version in the index")
    return previous == staged


def plan(changed: list[str]) -> list[ToolManifest]:
    """Manifests of registered tools touched by ``changed`` that still need a bump."""
    changed_posix = [Path(path).as_posix() for path in changed]
    manifests: list[ToolManifest] = []
    for tool in load_registered_tools():
        if not tool_changed(tool.path, changed_posix):
            continue
        manifest = resolve_manifest(tool)
        if should_bump(manifest):
            manifests.append(manifest)
    return manifests


def preflight_errors(manifests: list[ToolManifest]) -> list[str]:
    """Reasons the planned bumps cannot be written safely (empty when they can)."""
    errors: list[str] = []
    if manifests and repo_git.temporary_hook_index():
        names = ", ".join(m.manifest_rel_posix for m in manifests)
        errors.append(
            f"{names} need a version bump, which a path-limited commit (git commit -- <path>) "
            "cannot record in the real index; stage the changes and commit without paths"
        )
    for manifest in manifests:
        try:
            dirty = repo_git.has_unstaged_change(REPO_ROOT, manifest.manifest_rel_posix)
        except RuntimeError as exc:
            errors.append(str(exc))
            continue
        if dirty:
            errors.append(
                f"{manifest.manifest_rel_posix} needs a version bump but has unstaged changes "
                "that `git add` would commit; stage or stash them, then commit again"
            )
    return errors


def bump_command(manifest: ToolManifest) -> list[str]:
    if manifest.kind == "python":
        return ["uv", "version", "--bump", "patch", "--frozen"]
    return ["pnpm", "version", "patch", "--no-git-tag-version", "--no-git-checks"]


def _bump_file(manifest: ToolManifest) -> str:
    command = bump_command(manifest)
    result = subprocess.run(
        command,
        cwd=REPO_ROOT / manifest.tool.path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise ToolVersionError(
            f"failed to bump version for {manifest.tool.path} via {' '.join(command)}:\n"
            f"{result.stderr.strip() or result.stdout.strip()}"
        )
    return f"{manifest.tool.path}: {result.stdout.strip() or result.stderr.strip()}"


def apply(manifests: list[ToolManifest], *, dry_run: bool) -> list[str]:
    """Bump and stage every manifest; restore the original bytes of any that fail."""
    if dry_run:
        return [
            f"{m.tool.path}: would bump {m.manifest_rel_posix} via {' '.join(bump_command(m))}"
            for m in manifests
        ]
    originals: dict[str, tuple[Path, bytes]] = {}
    results: list[str] = []

    def restore(rel_paths: list[str]) -> None:
        for rel in rel_paths:
            path, data = originals[rel]
            path.write_bytes(data)

    try:
        for manifest in manifests:
            originals[manifest.manifest_rel_posix] = (
                manifest.manifest_path,
                manifest.manifest_path.read_bytes(),
            )
            results.append(_bump_file(manifest))
    except (ToolVersionError, OSError):
        restore(list(originals))
        raise

    failures = repo_git.add_paths(REPO_ROOT, list(originals))
    if failures:
        for rel_paths, _ in failures:
            restore(rel_paths)
        detail = "\n".join(f"{', '.join(paths)}: {error}" for paths, error in failures)
        raise ToolVersionError(f"failed to stage bumped manifests (restored them):\n{detail}")
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tool-version-bump",
        description=(
            "Bump patch versions for repo-tools.yaml registered tools whose staged "
            "files changed under that tool directory."
        ),
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print which tool manifests would be bumped without modifying files",
    )
    parser.add_argument("paths", nargs="*", help="changed paths (defaults to staged files)")
    return parser


def run(changed: list[str], *, dry_run: bool) -> int:
    manifests = plan(changed)
    errors = preflight_errors(manifests)
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 1
    results = apply(manifests, dry_run=dry_run)
    if results:
        for line in results:
            print(line)
    else:
        print("No registered tool manifests needed a version bump.")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    changed = args.paths if args.paths else staged_files()
    try:
        return run(changed, dry_run=args.dry_run)
    except ToolVersionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
