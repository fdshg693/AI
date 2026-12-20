"""Relock the umbrella's ``uv.lock`` and stage it for a pointer-update commit.

The workspace members live in submodules, but ``uv.lock`` belongs to the
umbrella: a submodule commit never writes it (hooks use ``uv run --frozen``),
and the umbrella commit that stages the new gitlink, or a change to the root
``pyproject.toml``, brings it up to date here.

``uv lock`` runs only when ``uv lock --check`` fails, so a commit that does not
change the lock needs no network. An unstaged ``uv.lock`` (a manual ``uv run``
rewrites it) is corrected if needed and staged too: it is a generated file.

Run by the ``lock`` phase of ``precommit``, or standalone with
``uv run --frozen python -m release.sync_uv_lock`` from ``maintenance/scripts``.
"""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
LOCK = "uv.lock"
MANIFEST = "pyproject.toml"


def member_submodules(root: Path) -> tuple[str, ...]:
    """Submodules (checked out or not) that hold a uv workspace member, sorted."""
    manifest = root / MANIFEST
    if not manifest.is_file():
        return ()
    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    members = data.get("tool", {}).get("uv", {}).get("workspace", {}).get("members", [])
    return tuple(
        sub
        for sub in sorted(repo_git.submodule_urls(root))
        if any(member == sub or member.startswith(f"{sub}/") for member in members)
    )


def _uv_lock(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["uv", "lock", *args],
        cwd=root,
        env=repo_git.clean_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def _unstaged(root: Path) -> bool:
    """Whether the index lacks the working tree's ``uv.lock`` (changed or untracked)."""
    return repo_git.show(root, "", LOCK) is None or repo_git.has_unstaged_change(root, LOCK)


def preflight_errors(root: Path) -> list[str]:
    """Reasons ``uv.lock`` cannot be relocked and staged safely (empty when it can)."""
    missing = sorted(repo_git.missing_submodules(root).intersection(member_submodules(root)))
    if missing:
        # uv silently drops the members of a missing directory from the lock.
        return [
            f"{', '.join(missing)}: not checked out, so `uv lock` would drop its workspace "
            "members from uv.lock; run `just sub-init`, then commit again"
        ]
    if repo_git.has_unstaged_change(root, MANIFEST):
        return [
            f"{MANIFEST} has unstaged changes that `uv lock` would read; "
            "stage or stash them, then commit again"
        ]
    unstaged = _unstaged(root)
    if unstaged and LOCK in repo_git.staged_in_origin(root, repo_git.UMBRELLA):
        return [
            f"{LOCK} is staged and also has unstaged changes; "
            f"`git add {LOCK}` (or unstage it), then commit again"
        ]
    if repo_git.temporary_hook_index() and (unstaged or _uv_lock(root, "--check").returncode):
        return [
            f"{LOCK} needs an update, which a path-limited commit (git commit -- <path>) "
            "cannot record in the real index; stage the changes and commit without paths"
        ]
    return []


def sync(root: Path) -> str:
    """Bring ``uv.lock`` up to date and stage it; return what was done.

    Raises RuntimeError, with the original file restored, when that fails.
    """
    path = root / LOCK
    original = path.read_bytes() if path.is_file() else None

    def restore() -> None:
        if original is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(original)

    relocked = _uv_lock(root, "--check").returncode != 0
    if relocked:
        result = _uv_lock(root)
        if result.returncode != 0:
            restore()
            raise RuntimeError(
                f"uv lock failed:\n{result.stderr.strip() or result.stdout.strip()}\n"
                f"fix the cause (e.g. no network), run `uv lock` and `git add {LOCK}`, "
                "then commit again"
            )
    if not _unstaged(root):
        return f"{LOCK} is up to date"
    failures = repo_git.add_paths(root, [LOCK])
    if failures:
        restore()
        raise RuntimeError(f"failed to stage {LOCK} (restored it): {failures[0][1]}")
    return f"{LOCK}: {'relocked and staged' if relocked else 'staged'}"


def main() -> int:
    try:
        print(sync(REPO_ROOT))
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
