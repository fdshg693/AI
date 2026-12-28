"""Skills for browser AI chats keep the frontmatter they are uploaded with."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill.util import skill_version_bump_check as bump  # noqa: E402
from skill.util.skill_frontmatter import CHAT_SKILLS_MARKER, find_skill_md_files  # noqa: E402

OLD = "---\nname: x\n---\nold\n"
NEW = "---\nname: x\n---\nnew\n"


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for folder in ("chat-skills/skills/chat", "chat-skills/_plugin/p/skills/agent"):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder / "SKILL.md").write_text(NEW, encoding="utf-8")
    (tmp_path / "chat-skills" / "skills" / CHAT_SKILLS_MARKER).touch()
    return tmp_path


def test_scanner_skips_chat_skills_but_not_the_plugin(repo: Path) -> None:
    assert [p.parent.name for p in find_skill_md_files(repo)] == ["agent"]


def test_bump_check_skips_chat_skills_but_not_the_plugin(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(bump, "REPO_ROOT", repo)
    monkeypatch.setattr(bump, "_git_show", lambda rev, path: OLD)
    agent = "chat-skills/_plugin/p/skills/agent/SKILL.md"
    paths = ["chat-skills/skills/chat/SKILL.md", agent]
    assert bump.find_unbumped_skill_md(paths) == [agent]
