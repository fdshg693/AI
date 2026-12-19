from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from analysis import churn  # noqa: E402


def _commit(sha: str, subject: str, *entries: str) -> str:
    """One commit as ``git log -z --numstat -M --format=%x1e%H%x09%s`` prints it."""
    return f"\x1e{sha}\t{subject}\0\n" + "".join(f"{entry}\0" for entry in entries)


# Newest first, as git log prints it.
LOG = (
    _commit("c3", "fix: tweak", "2\t1\tpkg/new.py", "1\t0\tREADME.md")
    + _commit("c2", "refactor: move", "0\t0\t", "pkg/old.py", "pkg/new.py")
    + _commit("c1", "feat: add", "10\t0\tpkg/old.py", "-\t-\timg.png")
)


def test_parse_log_reads_plain_and_renamed_entries() -> None:
    commits = churn.parse_log(LOG)
    assert [c.sha for c in commits] == ["c3", "c2", "c1"]
    assert commits[0].subject == "fix: tweak"
    assert [(c.path, c.old_path) for c in commits[1].changes] == [("pkg/new.py", "pkg/old.py")]
    assert [c.path for c in commits[2].changes] == ["pkg/old.py", "img.png"]


def test_renames_count_for_the_current_path_with_prefix() -> None:
    result = churn.Churn()
    churn.add_commits(result, "tools", churn.parse_log(LOG))
    assert result.revisions == {
        "tools/pkg/new.py": 3,
        "tools/README.md": 1,
        "tools/img.png": 1,
    }
    assert result.commits == 3


def test_bulk_commits_are_skipped_but_their_renames_followed() -> None:
    log = _commit("c2", "refactor(repo): reorganise", "0\t0\t", "a/x.py", "b/x.py") + _commit(
        "c1", "feat: add", "3\t0\ta/x.py"
    )
    result = churn.Churn()
    churn.add_commits(result, "", churn.parse_log(log))
    assert result.revisions == {"b/x.py": 1}
    assert (result.commits, result.bulk_skipped) == (1, 1)


def test_gitlink_lines_are_dropped() -> None:
    log = _commit("c1", "chore(repo): bump submodules", "1\t1\ttools", "2\t0\tjustfile")
    result = churn.Churn()
    churn.add_commits(result, "", churn.parse_log(log), frozenset({"tools"}))
    assert result.revisions == {"justfile": 1}


def test_availability_needs_every_repository() -> None:
    result = churn.Churn(repos=["."])
    assert result.available
    result.missing["tools"] = "shallow clone"
    assert not result.available
