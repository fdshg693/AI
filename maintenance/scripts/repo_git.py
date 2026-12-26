"""Git helpers that see the umbrella and its checked-out submodules as one tree.

The pre-commit tasks address files by umbrella-relative paths (``tools/llm/aim/...``,
``skills/plugins/...``). After the submodule split those files live in separate
repositories, so ``git diff --cached`` / ``git show`` / ``git add`` must run in
the repository that owns the path. A commit made inside a submodule runs the
same tasks (via the submodule's ``lefthook.yml``), so staged files are gathered
from every repository and reported with the submodule path as prefix.

Submodules are read from ``.gitmodules`` directly (no ``git config`` call), and a
submodule that is not checked out is skipped.

Inside a hook the tasks are scoped to the repository being committed (the
*origin*): ``precommit`` resolves it from ``--origin`` and exports it as
``PRECOMMIT_ORIGIN`` so every task reads only that repository's staged files
(:func:`scoped_staged_files`). Without it (manual runs) the staged files of
every repository are gathered as before.
"""

from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path, PurePosixPath

_PATH_LINE_RE = re.compile(r"^\s*path\s*=\s*(.+?)\s*$")

# Repository-local variables a git hook exports (``git rev-parse --local-env-vars``).
# They describe the repository whose hook is running (e.g. GIT_INDEX_FILE=.git/index,
# relative), so a git command run in another repository (umbrella <-> submodule)
# must not inherit them.
_LOCAL_GIT_ENV = (
    "GIT_ALTERNATE_OBJECT_DIRECTORIES",
    "GIT_COMMON_DIR",
    "GIT_CONFIG",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_PARAMETERS",
    "GIT_DIR",
    "GIT_GRAFT_FILE",
    "GIT_IMPLICIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_INTERNAL_SUPER_PREFIX",
    "GIT_NO_REPLACE_OBJECTS",
    "GIT_OBJECT_DIRECTORY",
    "GIT_PREFIX",
    "GIT_REPLACE_REF_BASE",
    "GIT_SHALLOW_FILE",
    "GIT_WORK_TREE",
)


# Umbrella-relative posix path of the repository a hook runs for ("." = umbrella).
ORIGIN_ENV = "PRECOMMIT_ORIGIN"
UMBRELLA = "."

# Waits before retrying a `git add` that lost the race for index.lock to a parallel hook job.
INDEX_LOCK_RETRY_SECONDS = (0.1, 0.2, 0.4, 0.8)


def clean_env() -> dict[str, str]:
    """The environment without the repository-local variables a git hook exports."""
    return {k: v for k, v in os.environ.items() if k not in _LOCAL_GIT_ENV}


def _git_dir(repo: Path) -> Path | None:
    clean = clean_env()
    result = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=repo,
        env=clean,
        capture_output=True,
        text=True,
        check=False,
    )
    return Path(result.stdout.strip()).resolve() if result.returncode == 0 else None


def _env_for(repo: Path) -> dict[str, str] | None:
    """Environment for git in ``repo``.

    Inherited (None) when no hook index is set or it belongs to ``repo`` (keeps a
    temporary index such as ``git commit -a`` uses); otherwise the hook-local
    variables are dropped so the command sees ``repo``'s own index.
    """
    index = os.environ.get("GIT_INDEX_FILE")
    if not index:
        return None
    index_path = Path(index)
    if not index_path.is_absolute():
        index_path = repo / index_path
    git_dir = _git_dir(repo)
    if git_dir is not None and index_path.resolve().parent == git_dir:
        return None
    return clean_env()


def temporary_hook_index() -> bool:
    """True when the running hook was given a temporary index (``git commit -- <path>``).

    ``git commit --only`` builds ``.git/next-index-<pid>.lock`` and discards it
    afterwards, so a file staged into it never reaches the real index.
    ``git commit -a``/``-i`` use ``.git/index.lock``, which becomes the index.
    """
    name = Path(os.environ.get("GIT_INDEX_FILE", "")).name
    return name.startswith("next-index-") and name.endswith(".lock")


def submodule_paths(root: Path) -> list[str]:
    """Posix paths (umbrella-relative) of checked-out submodules, longest first."""
    gitmodules = root / ".gitmodules"
    if not gitmodules.is_file():
        return []
    paths: list[str] = []
    for line in gitmodules.read_text(encoding="utf-8").splitlines():
        match = _PATH_LINE_RE.match(line)
        if match is None:
            continue
        rel = PurePosixPath(match.group(1)).as_posix()
        if (root / rel / ".git").exists():
            paths.append(rel)
    return sorted(paths, key=len, reverse=True)


def owner(root: Path, rel_posix: str) -> tuple[Path, str]:
    """Return (repository directory, path inside it) for an umbrella-relative path."""
    for sub in submodule_paths(root):
        if rel_posix.startswith(f"{sub}/"):
            return root / sub, rel_posix[len(sub) + 1 :]
    return root, rel_posix


def _staged_in(repo: Path, *, include_deleted: bool = False) -> list[str]:
    result = subprocess.run(
        [
            "git",
            "diff",
            "--name-only",
            "--cached",
            "--no-renames",
            f"--diff-filter={'ACDMR' if include_deleted else 'ACMR'}",
        ],
        cwd=repo,
        env=_env_for(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return [line for line in result.stdout.splitlines() if line.strip()]


def resolve_origin(root: Path, directory: Path) -> str:
    """Umbrella-relative path of the repository whose top level contains ``directory``.

    Returns ``"."`` for the umbrella or a checked-out submodule's path. Raises
    RuntimeError for any other repository (or no repository at all).
    """
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=directory,
        env=clean_env(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{directory}: not inside a git repository")
    top = Path(result.stdout.strip()).resolve()
    if top == root.resolve():
        return UMBRELLA
    for sub in submodule_paths(root):
        if (root / sub).resolve() == top:
            return sub
    raise RuntimeError(f"{top}: neither the umbrella {root} nor one of its checked-out submodules")


def hook_origin() -> str | None:
    """The origin exported by ``precommit`` (``PRECOMMIT_ORIGIN``), or None outside a hook."""
    return os.environ.get(ORIGIN_ENV) or None


def repo_dir(root: Path, origin: str) -> Path:
    return root if origin == UMBRELLA else root / origin


def in_origin(root: Path, origin: str, rel_posix: str) -> bool:
    """Whether the umbrella-relative path belongs to the ``origin`` repository."""
    return owner(root, rel_posix)[0] == repo_dir(root, origin)


def staged_in_origin(root: Path, origin: str, *, include_deleted: bool = False) -> list[str]:
    """Staged paths of one repository, umbrella-relative (submodule path as prefix)."""
    return _with_prefix(origin, _staged_in(repo_dir(root, origin), include_deleted=include_deleted))


def scoped_staged_files(root: Path, *, include_deleted: bool = False) -> list[str]:
    """Staged paths of the hook's origin repository, or of every repository outside a hook."""
    origin = hook_origin()
    if origin is None:
        return staged_files(root, include_deleted=include_deleted)
    return staged_in_origin(root, origin, include_deleted=include_deleted)


def staged_files(root: Path, *, include_deleted: bool = False) -> list[str]:
    """Staged paths of the umbrella and every checked-out submodule.

    Submodule paths are prefixed with the submodule's path. The umbrella's own
    gitlink entries (e.g. ``skills`` after a pointer update) are kept as-is so
    tasks can glob on them.
    """
    paths = _staged_in(root, include_deleted=include_deleted)
    for sub in submodule_paths(root):
        paths.extend(
            f"{sub}/{path}" for path in _staged_in(root / sub, include_deleted=include_deleted)
        )
    return paths


def _list_paths(repo: Path, *args: str) -> list[str]:
    """Paths printed by a git command that separates them with NUL (``-z``)."""
    result = subprocess.run(
        ["git", *args, "-z"],
        cwd=repo,
        env=_env_for(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return [path for path in result.stdout.split("\0") if path]


def _tracked_in(repo: Path) -> list[str]:
    return _list_paths(repo, "ls-files")


def _with_prefix(origin: str, paths: list[str]) -> list[str]:
    return paths if origin == UMBRELLA else [f"{origin}/{path}" for path in paths]


def tracked_in_origin(root: Path, origin: str) -> list[str]:
    """Index entries of one repository, umbrella-relative (submodule path as prefix)."""
    return _with_prefix(origin, _tracked_in(repo_dir(root, origin)))


def unstaged_in_origin(root: Path, origin: str) -> list[str]:
    """Tracked paths of one repository whose working tree differs from the index.

    Untracked files are not listed. Umbrella-relative, like :func:`tracked_in_origin`.
    """
    return _with_prefix(origin, _list_paths(repo_dir(root, origin), "diff", "--name-only"))


def tracked_files(root: Path) -> list[str]:
    """Index entries (``git ls-files``) of the umbrella and every checked-out submodule.

    Paths are umbrella-relative; submodule entries carry the submodule path as
    prefix. The umbrella's gitlinks (``skills`` etc.) are listed as-is.
    """
    paths = _tracked_in(root)
    for sub in submodule_paths(root):
        paths.extend(f"{sub}/{path}" for path in _tracked_in(root / sub))
    return paths


def ignored_files(root: Path, rel_paths: list[str]) -> set[str]:
    """Subset of umbrella-relative ``rel_paths`` that the owning repository ignores.

    Uses ``git check-ignore --no-index`` so a tracked file is still reported when
    a pattern matches it. One call per owning repository.
    """
    by_repo: dict[Path, list[tuple[str, str]]] = {}
    for rel in rel_paths:
        repo, inner = owner(root, rel)
        by_repo.setdefault(repo, []).append((rel, inner))
    ignored: set[str] = set()
    for repo, pairs in by_repo.items():
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--stdin", "-z"],
            cwd=repo,
            env=_env_for(repo),
            input="".join(f"{inner}\0" for _, inner in pairs),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        # 0: some paths ignored, 1: none ignored, anything else: error.
        if result.returncode not in (0, 1):
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
        hits = {path for path in result.stdout.split("\0") if path}
        ignored.update(rel for rel, inner in pairs if inner in hits)
    return ignored


def show(root: Path, rev: str, rel_posix: str) -> str | None:
    """``git show <rev>:<path>`` in the repository owning the path, or None."""
    repo, inner = owner(root, rel_posix)
    result = subprocess.run(
        ["git", "show", f"{rev}:{inner}"],
        cwd=repo,
        env=_env_for(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def has_unstaged_change(root: Path, rel_posix: str) -> bool:
    """Whether the working-tree file differs from its index entry (``git diff --quiet``)."""
    repo, inner = owner(root, rel_posix)
    result = subprocess.run(
        ["git", "diff", "--quiet", "--", inner],
        cwd=repo,
        env=_env_for(repo),
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(f"git diff failed for {rel_posix}")
    return result.returncode == 1


def _only_plans(repo: Path, *args: str) -> bool:
    """Whether every path a git command lists is in the ``plans/`` folder of ``repo``.

    ``args`` print NUL-separated paths. False when the command fails (e.g. a commit that
    is not in the local clone), so an undecidable difference is treated as a real one.
    """
    try:
        paths = _list_paths(repo, *args)
    except RuntimeError:
        return False
    return all(path.startswith("plans/") for path in paths)


def submodule_freshness_errors(root: Path, submodules: tuple[str, ...]) -> list[str]:
    """Problems that make a checked-out submodule unfit as input for umbrella generators.

    A generator reads the submodule's working tree, but the umbrella commit
    records the staged gitlink. Both agree only when the submodule's HEAD is the
    staged gitlink and the submodule has no tracked changes or untracked files.
    Differences inside the submodule's ``plans/`` do not count: no generator reads
    them, and plans are committed far more often than the pointer is updated.
    """
    errors: list[str] = []
    checked_out = set(submodule_paths(root))
    for sub in submodules:
        if sub not in checked_out:
            continue
        sub_dir = root / sub
        pointer = subprocess.run(
            ["git", "rev-parse", f":{sub}"],
            cwd=root,
            env=_env_for(root),
            capture_output=True,
            text=True,
            check=False,
        )
        # The trees are compared, not the commits: only the content matters here.
        if pointer.returncode or not _only_plans(
            sub_dir, "diff", "--name-only", "--no-renames", pointer.stdout.strip(), "HEAD"
        ):
            errors.append(f"{sub}: HEAD is not the gitlink staged in the umbrella")
        if not (
            _only_plans(sub_dir, "diff", "--name-only", "--no-renames", "HEAD")
            and _only_plans(sub_dir, "diff", "--name-only", "--no-renames", "--cached", "HEAD")
            and _only_plans(sub_dir, "ls-files", "--others", "--exclude-standard")
        ):
            errors.append(f"{sub}: has uncommitted or untracked changes")
    return errors


def add(root: Path, rel_posix: str) -> subprocess.CompletedProcess[str]:
    """``git add -- <path>`` in the repository owning the path."""
    repo, inner = owner(root, rel_posix)
    return subprocess.run(
        ["git", "add", "--", inner],
        cwd=repo,
        env=_env_for(repo),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def add_paths(root: Path, rel_paths: list[str]) -> list[tuple[list[str], str]]:
    """``git add`` the paths, one call per owning repository.

    Returns ``(paths, error)`` for each repository whose ``git add`` failed;
    a failed call leaves that repository's index unchanged. A call that fails on
    ``index.lock`` (a parallel hook job is staging) is retried for a moment.
    """
    by_repo: dict[Path, list[tuple[str, str]]] = {}
    for rel in rel_paths:
        repo, inner = owner(root, rel)
        by_repo.setdefault(repo, []).append((rel, inner))
    failures: list[tuple[list[str], str]] = []
    for repo, pairs in by_repo.items():
        for delay in (*INDEX_LOCK_RETRY_SECONDS, None):
            result = subprocess.run(
                ["git", "add", "--", *(inner for _, inner in pairs)],
                cwd=repo,
                env=_env_for(repo),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            if result.returncode == 0 or delay is None or "index.lock" not in result.stderr:
                break
            time.sleep(delay)
        if result.returncode != 0:
            failures.append(
                ([rel for rel, _ in pairs], result.stderr.strip() or result.stdout.strip())
            )
    return failures


def submodule_urls(root: Path) -> dict[str, str]:
    """Posix path -> url for every submodule in ``.gitmodules`` (checked out or not)."""
    gitmodules = root / ".gitmodules"
    if not gitmodules.is_file():
        return {}
    result: dict[str, str] = {}
    path: str | None = None
    url: str | None = None
    for line in [*gitmodules.read_text(encoding="utf-8").splitlines(), "["]:
        stripped = line.strip()
        if stripped.startswith("["):
            if path and url:
                result[path] = url
            path = url = None
            continue
        key, sep, value = stripped.partition("=")
        if not sep:
            continue
        if key.strip() == "path":
            path = PurePosixPath(value.strip()).as_posix()
        elif key.strip() == "url":
            url = value.strip()
    return result


def missing_submodules(root: Path) -> set[str]:
    """Submodules in ``.gitmodules`` that are not checked out (never initialized or deinit)."""
    return set(submodule_urls(root)) - set(submodule_paths(root))


def under_any(rel_posix: str, submodules: set[str]) -> bool:
    """Whether the umbrella-relative path is one of ``submodules`` or inside one."""
    return any(rel_posix == sub or rel_posix.startswith(f"{sub}/") for sub in submodules)
