from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
import repo_git  # noqa: E402
from check import check_text_links  # noqa: E402

SOURCE = precommit.REPO_ROOT / check_text_links.TEXTGRAPH
PACKAGE = check_text_links.TEXTGRAPH / "textgraph"
IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *IDENTITY, *args], cwd=root, check=True, capture_output=True)


def _init(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "README.md").write_text("[ガイド](docs/ガイド.md)\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "ガイド.md").write_text("# ガイド\n", encoding="utf-8")
    _git(root, "init", "-q")
    _git(root, "add", "README.md", "docs")
    _git(root, "commit", "-q", "--no-verify", "-m", "init")


@pytest.fixture
def umbrella(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with one good link, the real textgraph in ``tools/`` (untracked) and a hook."""
    for name in repo_git._LOCAL_GIT_ENV:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(repo_git.ORIGIN_ENV, repo_git.UMBRELLA)
    monkeypatch.setattr(check_text_links, "REPO_ROOT", tmp_path)
    _init(tmp_path)
    shutil.copytree(
        SOURCE / "textgraph", tmp_path / PACKAGE, ignore=shutil.ignore_patterns("__pycache__")
    )
    return tmp_path


def test_a_commit_that_breaks_nothing_passes(
    umbrella: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    (umbrella / "docs/ガイド.md").write_text("# ガイド\n\nmore\n", encoding="utf-8")
    _git(umbrella, "add", "docs")
    assert check_text_links.main([]) == 0
    assert "warning" not in capfd.readouterr().err


def test_deleting_a_target_stops_the_commit(
    umbrella: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    _git(umbrella, "rm", "-q", "docs/ガイド.md")
    assert check_text_links.main([]) == 1
    assert "README.md:1: docs/ガイド.md -> " in capfd.readouterr().err


def test_a_forgotten_git_add_is_explained(
    umbrella: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    (umbrella / "new.md").write_text("[x](other.md)\n", encoding="utf-8")
    (umbrella / "other.md").write_text("x\n", encoding="utf-8")
    _git(umbrella, "add", "new.md")
    assert check_text_links.main([]) == 1
    assert "git add" in capfd.readouterr().err


def test_unstaged_breakage_does_not_stop_the_commit(umbrella: Path) -> None:
    (umbrella / "README.md").write_text("[x](gone.md)\n", encoding="utf-8")
    assert check_text_links.main([]) == 0


def test_only_the_origin_repository_is_checked(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _init(umbrella / "sub")
    _git(umbrella / "sub", "rm", "-q", "docs/ガイド.md")
    assert check_text_links.main([]) == 0
    monkeypatch.setenv(repo_git.ORIGIN_ENV, "sub")
    assert check_text_links.main([]) == 1


def test_the_temporary_index_of_a_hook_is_used(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index = umbrella / ".git" / "next-index-1.lock"
    shutil.copy(umbrella / ".git" / "index", index)
    monkeypatch.setenv("GIT_INDEX_FILE", str(index))
    _git(umbrella, "rm", "-q", "--cached", "docs/ガイド.md")
    assert check_text_links.main([]) == 1
    monkeypatch.delenv("GIT_INDEX_FILE")
    assert check_text_links.main([]) == 0


@pytest.mark.parametrize("damage", ["syntax", "crash", "missing"])
def test_a_broken_textgraph_only_warns(
    umbrella: Path, capfd: pytest.CaptureFixture[str], damage: str
) -> None:
    _git(umbrella, "rm", "-q", "docs/ガイド.md")
    if damage == "missing":
        shutil.rmtree(umbrella / "tools")
    else:
        text = "def broken(:\n" if damage == "syntax" else "raise RuntimeError('boom')\n"
        (umbrella / PACKAGE / "check.py").write_text(text, encoding="utf-8")
    assert check_text_links.main([]) == 0
    assert "warning: links were not checked" in capfd.readouterr().err


def test_outside_a_hook_everything_is_checked_and_failures_count(
    umbrella: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv(repo_git.ORIGIN_ENV)
    assert check_text_links.main([]) == 0
    (umbrella / "README.md").write_text("[x](gone.md)\n", encoding="utf-8")
    assert check_text_links.main([]) == 1
    assert check_text_links.main(["docs"]) == 0
    (umbrella / PACKAGE / "check.py").write_text("def broken(:\n", encoding="utf-8")
    assert check_text_links.main([]) != 0


@pytest.mark.parametrize("origin", [repo_git.UMBRELLA, "skills"])
def test_the_task_runs_on_every_commit(origin: str) -> None:
    selected = precommit.select(precommit.CHECK_TASKS, [PurePosixPath("x/any.bin")], origin)
    assert "text-links-check" in {task.name for task in selected}
