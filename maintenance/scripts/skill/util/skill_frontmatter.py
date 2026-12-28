"""Shared helpers for locating SKILL.md files and reading their YAML frontmatter.

Frontmatter is parsed with yaml.safe_load for reading, but the raw text block is
kept around so callers that need to *patch* a field (e.g. add a missing one) can
do a minimal text edit instead of a full yaml.dump — SKILL.md frontmatter in this
repo often contains hand-written comments that a round-trip dump would destroy.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from links.fs import walk_no_links

# Experiments hold working copies that can diverge from the maintained skills.
EXPERIMENTS_DIRECTORY = "experiments"

EXCLUDED_DIRECTORY_NAMES = {
    ".git",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    ".astro",
    "generated",
}

# A directory holding this file is a gitignored workspace copy of skills that
# live elsewhere (plugin_meta/generate/generate_workspace_copies.py). Scans skip
# it so a skill is never counted or rewritten twice.
WORKSPACE_COPY_MARKER = ".agent-compat-copy"
# A directory holding this file contains format samples for other AI tools
# (agent-compat/formats/). Their SKILL.md files are examples, not skills.
FORMAT_SAMPLES_MARKER = ".format-samples"
# A directory holding this file contains skills for browser AI chats
# (chat-skills/skills/, chat-skills/probes/). They are uploaded to the chat apps as
# they are, so this repository's own `meta:` block must not be written into them.
CHAT_SKILLS_MARKER = ".chat-skills"
NOT_SKILL_MARKERS = frozenset({WORKSPACE_COPY_MARKER, FORMAT_SAMPLES_MARKER, CHAT_SKILLS_MARKER})


@dataclass
class SkillFrontmatter:
    path: Path
    text: str
    raw: str
    raw_end: int
    data: dict[str, Any]

    def with_raw(self, new_raw: str) -> str:
        """Return the full file text with the frontmatter block replaced by new_raw."""
        return self.text[:3] + new_raw + self.text[self.raw_end :]


def is_marked_not_skill(path: Path, root: Path) -> bool:
    """Whether a folder between ``root`` and ``path`` holds one of NOT_SKILL_MARKERS."""
    return any(
        (parent / marker).is_file()
        for parent in path.parents
        if parent.is_relative_to(root)
        for marker in NOT_SKILL_MARKERS
    )


def find_skill_md_files(root: Path) -> list[Path]:
    # Prune excluded directories during the walk: rglob() would descend into
    # node_modules/.venv first and filter afterwards, which costs seconds per call.
    # Junctions are pruned too (os.walk follows them), so a skill reachable through
    # a junction is never counted or rewritten twice.
    found = []
    for dir_path, dir_names, file_names in walk_no_links(root, EXCLUDED_DIRECTORY_NAMES):
        if Path(dir_path) == root and EXPERIMENTS_DIRECTORY in dir_names:
            dir_names.remove(EXPERIMENTS_DIRECTORY)
        if NOT_SKILL_MARKERS.intersection(file_names):
            dir_names[:] = []
            continue
        if "SKILL.md" in file_names:
            found.append(Path(dir_path) / "SKILL.md")
    return sorted(found)


def target_skill_md_files(root: Path) -> list[Path]:
    """SKILL.md files a fixer may rewrite.

    Every SKILL.md (:func:`find_skill_md_files`) outside a hook; inside a
    ``precommit`` hook only those staged in the origin repository, so a commit
    never rewrites files of another repository or files it does not commit.
    """
    import repo_git  # maintenance/scripts top level; only needed for the hook scope

    found = find_skill_md_files(root)
    if repo_git.hook_origin() is None:
        return found
    staged = {path for path in repo_git.scoped_staged_files(root) if path.endswith("SKILL.md")}
    return [path for path in found if path.relative_to(root).as_posix() in staged]


def read_frontmatter(skill_md_path: Path) -> SkillFrontmatter | None:
    return parse_frontmatter(skill_md_path, skill_md_path.read_text(encoding="utf-8"))


def parse_frontmatter(skill_md_path: Path, text: str) -> SkillFrontmatter | None:
    """Frontmatter of ``text``, the content of ``skill_md_path`` (which is not read)."""
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    raw = text[3:end]
    try:
        data = yaml.safe_load(raw)
    except yaml.YAMLError:
        return None
    if not isinstance(data, dict):
        return None
    return SkillFrontmatter(path=skill_md_path, text=text, raw=raw, raw_end=end, data=data)
