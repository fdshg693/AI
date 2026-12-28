from __future__ import annotations

import subprocess
import sys
from pathlib import Path, PurePosixPath

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
import repo_git  # noqa: E402
from skill.check import check_skill_changelog as csc  # noqa: E402

GOOD = "# Changelog\n\n## 1.2.0 - 2026-12-28\n\n### Added\n\n- x\n\n## 1.0.0 - 2026-01-01\n"


@pytest.fixture(autouse=True)
def _outside_a_hook(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(repo_git.ORIGIN_ENV, raising=False)


@pytest.mark.parametrize("version", ["1.2.0", "1.2.1", "1.10.0"])
def test_versions_without_a_release_are_fine(version: str) -> None:
    assert csc.check_text(GOOD, version) == []


def test_headings_in_a_code_block_are_not_releases() -> None:
    assert csc.check_text(f"{GOOD}\n```markdown\n## X.Y.Z - date\n```\n", "1.2.0") == []


@pytest.mark.parametrize(
    "title",
    ["Unreleased", "v1.0.0 - 2026-01-01", "1.0 - 2026-01-01", "1.0.0", "[1.0.0] - 2026-01-01"],
)
def test_malformed_heading(title: str) -> None:
    [(line, message)] = csc.check_text(f"# Changelog\n\n## {title}\n", "1.0.0")
    assert line == 3
    assert "`## X.Y.Z - YYYY-MM-DD`" in message


def test_date_that_does_not_exist() -> None:
    assert csc.check_text("## 1.0.0 - 2026-02-30\n", "1.0.0") == [
        (1, "the date 2026-02-30 does not exist")
    ]


def test_order_is_numeric_and_newest_first() -> None:
    assert csc.check_text("## 1.10.0 - 2026-01-02\n## 1.9.0 - 2026-01-01\n", "1.10.0") == []
    [(line, message)] = csc.check_text("## 1.9.0 - 2026-01-01\n## 1.10.0 - 2026-01-02\n", "1.10.0")
    assert line == 2
    assert "newest first" in message


def test_repeated_release_is_reported_once() -> None:
    text = "## 1.1.0 - 2026-01-02\n## 1.0.0 - 2026-01-01\n## 1.1.0 - 2026-01-02\n"
    assert csc.check_text(text, "1.1.0") == [(3, "1.1.0 is also listed on line 1")]


def test_release_newer_than_the_skill() -> None:
    assert csc.check_text(GOOD, "1.1.9") == [(3, "1.2.0 is newer than meta.version 1.1.9")]


@pytest.mark.parametrize("version", [None, 1.2, "1.2", "1.2.0-beta"])
def test_meta_version_that_cannot_be_compared(version: object) -> None:
    [(line, message)] = csc.check_text(GOOD, version)
    assert line == 0
    assert "X.Y.Z" in message


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, env=repo_git.clean_env(), check=True)


def write(root: Path, folder: str, *, version: str = "1.2.0", changelog: str = GOOD) -> None:
    (root / folder).mkdir(parents=True, exist_ok=True)
    skill = f"---\nname: x\nmeta:\n  version: {version}\n---\n"
    (root / folder / "SKILL.md").write_text(skill, encoding="utf-8")
    (root / folder / "CHANGELOG.md").write_text(changelog, encoding="utf-8")


def commit(repo: Path) -> None:
    git(repo, "add", "-A")
    git(repo, "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x")


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """An umbrella with one valid skill, and a ``tools`` submodule with another."""
    (tmp_path / "tools").mkdir()
    git(tmp_path, "init", "-q")
    git(tmp_path / "tools", "init", "-q")
    (tmp_path / ".gitmodules").write_text('[submodule "tools"]\n\tpath = tools\n', "utf-8")
    write(tmp_path, "tools/_plugin/s")
    commit(tmp_path / "tools")
    write(tmp_path, "own/s")
    commit(tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    ("name", "change"),
    [
        ("CHANGELOG.md", {"changelog": GOOD.replace("1.2.0", "1.3.0")}),
        ("SKILL.md", {"version": "1.1.0"}),
    ],
)
def test_a_submodule_commit_of_either_file_is_checked(
    root: Path, monkeypatch: pytest.MonkeyPatch, name: str, change: dict[str, str]
) -> None:
    monkeypatch.setenv(repo_git.ORIGIN_ENV, "tools")
    assert csc.check(root) == []
    write(root, "tools/_plugin/s", **change)
    git(root / "tools", "add", f"_plugin/s/{name}")
    [violation] = csc.check(root)
    assert violation.startswith("tools/_plugin/s/CHANGELOG.md:3: ")
    assert "newer than meta.version" in violation
    monkeypatch.setenv(repo_git.ORIGIN_ENV, ".")
    assert csc.check(root) == []


def test_an_unstaged_bump_does_not_count(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(repo_git.ORIGIN_ENV, ".")
    write(root, "own/s", version="1.3.0", changelog=GOOD.replace("1.2.0", "1.3.0"))
    git(root, "add", "own/s/CHANGELOG.md")
    assert len(csc.check(root)) == 1
    git(root, "add", "own/s/SKILL.md")
    assert csc.check(root) == []


def test_deleting_either_file_is_not_a_violation(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(repo_git.ORIGIN_ENV, ".")
    git(root, "rm", "-q", "own/s/CHANGELOG.md")
    assert csc.check(root) == []


def test_without_a_hook_every_skill_is_checked_and_other_changelogs_are_not(root: Path) -> None:
    bad = "## Unreleased\n"
    write(root, "own/s", changelog=bad)
    write(root, "tools/_plugin/s", changelog=bad)
    write(root, "experiments/copy", changelog=bad)
    write(root, "chat/s", changelog=bad)
    (root / "chat/.chat-skills").touch()
    (root / "own/CHANGELOG.md").write_text(bad, encoding="utf-8")
    commit(root / "tools")
    commit(root)
    assert [line.split(":")[0] for line in csc.check(root)] == [
        "own/s/CHANGELOG.md",
        "tools/_plugin/s/CHANGELOG.md",
    ]


def test_the_skill_tools_cli_changelog_is_valid() -> None:
    folder = csc.REPO_ROOT / "tools/_plugin/my-tools/skills/skill-tools-cli"
    skill = csc.parse_frontmatter(
        folder / "SKILL.md", (folder / "SKILL.md").read_text(encoding="utf-8")
    )
    assert skill is not None
    changelog = (folder / "CHANGELOG.md").read_text(encoding="utf-8")
    assert csc.check_text(changelog, skill.data["meta"]["version"]) == []


@pytest.mark.parametrize("name", ["CHANGELOG.md", "SKILL.md"])
def test_precommit_runs_it_for_either_file(name: str) -> None:
    path = PurePosixPath("tools/_plugin/my-tools/skills/x") / name
    selected = precommit.select(precommit.CHECK_TASKS, [path], "tools")
    assert "skill-changelog-check" in {task.name for task in selected}
