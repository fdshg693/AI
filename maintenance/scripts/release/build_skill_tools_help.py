"""Regenerate skill-tools' ``docs/cli-reference.md`` when its version changes.

The page is every ``--help`` of the skill-tools CLI on one Markdown page, built
by ``skill_tools.cli.help_doc`` (skill-tools is a member of the umbrella's uv
workspace, so it is imported in-process). It is a generated file: the parsers'
help / description / epilog are its source.

Inside a hook (``PRECOMMIT_ORIGIN`` set) the task runs after
``tool-version-bump`` and only when skill-tools lives in the committing
repository and the version in the index differs from ``HEAD`` (an automatic or
a staged manual bump). It then rewrites the page and stages it itself: lefthook's
``stage_fixed`` re-stages only files that were already staged. Outside a hook
(``precommit fix --all`` in CI, or a manual run) it rewrites the page
unconditionally and stages nothing, so CI's ``git diff --exit-code`` catches a
committed page that is out of date.

The safety checks run in ``precommit preflight`` (:func:`preflight_errors`),
before any fix task writes: when the version is about to change, the page and
the sources it is built from must have no unstaged changes, and the commit must
not use a temporary index (``git commit -- <path>``).

Run standalone via ``just --justfile maintenance/scripts/justfile skill-tools-help-doc``.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402
from release import bump_tool_versions  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOL_KEY = "skill-tools"
PAGE = "docs/cli-reference.md"
# Inputs of the page besides the parsers' text: the version comes from pyproject.toml.
SOURCES = ("skill_tools", "pyproject.toml")

_PAGE_VERSION_RE = re.compile(rf"生成元: {re.escape(TOOL_KEY)} (\S+?)。")


class HelpDocError(RuntimeError):
    """Raised when the page cannot be regenerated or staged safely."""


def tool_manifest() -> bump_tool_versions.ToolManifest | None:
    """skill-tools' manifest, or None when it is not registered or not checked out."""
    for tool in bump_tool_versions.load_registered_tools():
        if tool.key == TOOL_KEY and (REPO_ROOT / tool.path).is_dir():
            return bump_tool_versions.resolve_manifest(tool)
    return None


def page_rel(manifest: bump_tool_versions.ToolManifest) -> str:
    return f"{manifest.tool.path}/{PAGE}"


def in_hook_origin(manifest: bump_tool_versions.ToolManifest) -> bool:
    origin = repo_git.hook_origin()
    return origin is not None and repo_git.in_origin(REPO_ROOT, origin, manifest.tool.path)


def version_changed(manifest: bump_tool_versions.ToolManifest) -> bool:
    """Whether the index holds a different version than ``HEAD`` (or a new manifest)."""
    previous = bump_tool_versions.head_version(manifest)
    return previous is None or previous != bump_tool_versions.index_version(manifest)


def page_version(text: str) -> str | None:
    """The version written in the page's header note, or None."""
    match = _PAGE_VERSION_RE.search(text)
    return match.group(1) if match else None


def preflight_errors(bumps: list[bump_tool_versions.ToolManifest]) -> list[str]:
    """Reasons the page cannot be regenerated safely in this commit (empty when it can).

    ``bumps`` are the manifests ``tool-version-bump`` is about to bump. Nothing is
    checked unless skill-tools is in the committing repository and its version
    changes in this commit.
    """
    manifest = tool_manifest()
    if manifest is None or not in_hook_origin(manifest):
        return []
    planned = any(m.manifest_rel_posix == manifest.manifest_rel_posix for m in bumps)
    if not (planned or version_changed(manifest)):
        return []
    page = page_rel(manifest)
    if repo_git.temporary_hook_index():
        return [
            f"{page} is regenerated when the {TOOL_KEY} version changes, which a "
            "path-limited commit (git commit -- <path>) cannot record in the real index; "
            "stage the changes and commit without paths"
        ]
    errors: list[str] = []
    for rel in (page, *(f"{manifest.tool.path}/{source}" for source in SOURCES)):
        if repo_git.has_unstaged_change(REPO_ROOT, rel):
            errors.append(
                f"{rel} has unstaged changes, but {page} is regenerated from the working "
                f"tree when the {TOOL_KEY} version changes; stage or stash them, then commit again"
            )
    return errors


def render_page() -> str:
    from skill_tools.cli import help_doc

    return help_doc.render()


def write_page(path: Path, page: str) -> bool:
    """Write ``page`` to ``path``; True when the content changed."""
    try:
        if path.read_bytes() == page.encode("utf-8"):
            return False
    except FileNotFoundError:
        pass
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(page)
    return True


def build(*, stage: bool) -> str:
    """Regenerate the page; with ``stage``, ``git add`` it (restoring it if that fails)."""
    manifest = tool_manifest()
    if manifest is None:
        return f"{TOOL_KEY} is not registered or not checked out; nothing to build."
    rel = page_rel(manifest)
    path = REPO_ROOT / rel
    original = path.read_bytes() if path.is_file() else None
    page = render_page()
    changed = write_page(path, page)
    if stage and repo_git.show(REPO_ROOT, "", rel) != page:
        failures = repo_git.add_paths(REPO_ROOT, [rel])
        if failures:
            if original is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(original)
            detail = "\n".join(error for _, error in failures)
            raise HelpDocError(f"failed to stage {rel} (restored it):\n{detail}")
        return f"{rel}: regenerated and staged"
    return f"{rel}: {'regenerated' if changed else 'up to date'}"


def run() -> str:
    """Regenerate per the mode: always outside a hook, on a version change inside one."""
    if repo_git.hook_origin() is None:
        return build(stage=False)
    manifest = tool_manifest()
    if manifest is None or not in_hook_origin(manifest):
        return f"{TOOL_KEY} is not in the committing repository; nothing to build."
    if not version_changed(manifest):
        return f"{TOOL_KEY} version unchanged; {page_rel(manifest)} left as is."
    return build(stage=True)


def build_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="skill-tools-help-doc",
        description=(
            "Regenerate tools/skill-tools/docs/cli-reference.md (inside a pre-commit hook: "
            "only when the skill-tools version changes, and stage it)."
        ),
    )


def main(argv: list[str] | None = None) -> int:
    build_parser().parse_args(argv)
    try:
        print(run())
    except RuntimeError as exc:  # HelpDocError, ToolVersionError, git failures
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
