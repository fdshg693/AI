"""Change frequency (churn) per file across the umbrella and its submodules.

One ``git log --no-merges --numstat -M -z`` per repository; submodule paths get
the submodule prefix so they line up with the umbrella-relative finding paths.
Every repository starts on 2026-11-10 (import), and the umbrella paths from
before the submodule split equal the submodule paths after it, so the counts are
simply added up by path.

- Renames (``git mv``) are followed newest first: a change made under an old
  path counts for the path the file has now. ``--follow`` only works for one
  file, so it is not used.
- Bulk commits (moves, imports, repo-wide rewrites) are not counted, with the
  same rule as ``skill/query/rank_skill_risk.py`` (``is_bulk_commit``). Their
  renames are still followed.
- Gitlink lines in the umbrella log (the path is a submodule path) are dropped.
- A shallow clone (CI ``actions/checkout``) has no usable history: the
  repository is reported in :attr:`Churn.missing` and the score falls back to
  complexity only.
"""

from __future__ import annotations

import subprocess
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import repo_git
from skill.query.rank_skill_risk import is_bulk_commit


@dataclass
class Change:
    path: str
    # Set for a rename: the path before this commit.
    old_path: str | None = None


@dataclass
class Commit:
    sha: str
    subject: str
    changes: list[Change]


@dataclass
class Churn:
    # Umbrella-relative path (as it is now) -> number of substantive commits.
    revisions: Counter[str] = field(default_factory=Counter)
    commits: int = 0
    bulk_skipped: int = 0
    # Repositories ("." = umbrella) whose history was read / could not be used.
    repos: list[str] = field(default_factory=list)
    missing: dict[str, str] = field(default_factory=dict)
    since: str | None = None

    @property
    def available(self) -> bool:
        return bool(self.repos) and not self.missing

    def summary(self) -> dict[str, object]:
        return {
            "since": self.since,
            "commits": self.commits,
            "bulk_skipped": self.bulk_skipped,
            "files_changed": len(self.revisions),
            "max_revisions": max(self.revisions.values(), default=0),
            "repos": self.repos,
            "missing": self.missing,
        }


def parse_log(text: str) -> list[Commit]:
    """Commits from ``git log -z --numstat -M --format=%x1e%H%x09%s`` (newest first)."""
    commits: list[Commit] = []
    for block in text.split("\x1e"):
        if not block.strip("\n\0"):
            continue
        header, _, rest = block.partition("\0")
        sha, _, subject = header.strip("\n").partition("\t")
        tokens = rest.lstrip("\n").split("\0")
        changes: list[Change] = []
        index = 0
        while index < len(tokens):
            token = tokens[index].lstrip("\n")
            index += 1
            parts = token.split("\t", 2)
            if len(parts) != 3:
                continue
            if parts[2]:
                changes.append(Change(parts[2]))
            elif index + 1 < len(tokens):
                # Rename: "added\tdeleted\t" then the old and the new path.
                changes.append(Change(tokens[index + 1], old_path=tokens[index]))
                index += 2
        commits.append(Commit(sha=sha, subject=subject, changes=changes))
    return commits


def add_commits(
    churn: Churn, prefix: str, commits: list[Commit], gitlinks: frozenset[str] = frozenset()
) -> None:
    """Count ``commits`` (newest first) of the repository at ``prefix`` ("" = umbrella)."""
    # Path at some point in history -> the path that file has now.
    current: dict[str, str] = {}
    for commit in commits:
        changes = [c for c in commit.changes if _full(prefix, c.path) not in gitlinks]
        bulk = is_bulk_commit(commit.subject, len(changes))
        if bulk:
            churn.bulk_skipped += 1
        elif changes:
            churn.commits += 1
        for change in changes:
            path = _full(prefix, change.path)
            now = current.get(path, path)
            if not bulk:
                churn.revisions[now] += 1
            if change.old_path is not None:
                current[_full(prefix, change.old_path)] = now


def _full(prefix: str, path: str) -> str:
    return f"{prefix}/{path}" if prefix else path


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", "core.quotePath=false", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def collect(root: Path, since: str | None = None) -> Churn:
    churn = Churn(since=since)
    submodules = repo_git.submodule_paths(root)
    gitlinks = frozenset(repo_git.submodule_urls(root)) | frozenset(submodules)
    for prefix in ["", *sorted(submodules)]:
        repo = root / prefix if prefix else root
        name = prefix or repo_git.UMBRELLA
        shallow = _git(repo, "rev-parse", "--is-shallow-repository")
        if shallow.returncode != 0:
            churn.missing[name] = shallow.stderr.strip() or "git rev-parse failed"
            continue
        if shallow.stdout.strip() == "true":
            churn.missing[name] = "shallow clone"
            continue
        args = ["log", "--no-merges", "--numstat", "-M", "-z", "--format=%x1e%H%x09%s"]
        if since:
            args.append(f"--since={since}")
        result = _git(repo, *args)
        if result.returncode != 0:
            churn.missing[name] = result.stderr.strip() or "git log failed"
            continue
        churn.repos.append(name)
        add_commits(
            churn, prefix, parse_log(result.stdout), gitlinks if not prefix else frozenset()
        )
    return churn
