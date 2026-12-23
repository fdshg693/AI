"""Check meta.needs_skills / meta.needs_hooks of every SKILL.md.

skill-tools installs these together with the skill, so a wrong name reaches
users. Each value must be a comma-separated string (missing = ``none``) where

- ``needs_skills`` names exactly one skill distributed through ``ai-tools.yaml``
  (an external skill such as ``superpowers:...`` cannot be installed);
- ``needs_hooks`` names a hook of the catalog ``registry/repo-hooks.yaml`` points
  at, with ``distributable: true``.

A SKILL.md that is not distributed itself (``maintenance/plugin/**``, nested
parts) must not declare either field. Cycles are allowed: both skills are
installed. Names that may live in a submodule that is not checked out are
skipped; CI checks them all.

Wired into ``precommit check`` and CI; run manually with
``just --justfile maintenance/scripts/justfile skill-needs-check``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

import repo_git
from skill.util.skill_frontmatter import find_skill_md_files, read_frontmatter
from skill.util.skill_tool_graph import split_meta_csv

REPO_ROOT = Path(__file__).resolve().parents[4]
FIELDS = ("needs_skills", "needs_hooks")


def distributed_skills(root: Path, missing: set[str]) -> tuple[dict[str, list[str]], bool]:
    """Skill name -> SKILL.md paths, and whether some plugin could not be read."""
    config = yaml.safe_load((root / "registry" / "ai-tools.yaml").read_text(encoding="utf-8"))
    skills: dict[str, list[str]] = {}
    partial = False
    for tool in config["tools"].values():
        for plugin in tool.get("plugins") or []:
            if repo_git.under_any(plugin["path"], missing):
                partial = True
                continue
            base = root / plugin["path"]
            if plugin["skills_layout"] == "subdir":
                base = base / "skills"
            for skill_md in sorted(base.glob("*/SKILL.md")):
                frontmatter = read_frontmatter(skill_md)
                name = frontmatter.data.get("name") if frontmatter else None
                if isinstance(name, str):
                    rel = skill_md.relative_to(root).as_posix()
                    skills.setdefault(name.strip(), []).append(rel)
    return skills, partial


def hook_catalog(root: Path, missing: set[str]) -> dict[str, bool] | None:
    """Hook id -> distributable, or None when the catalog is not checked out."""
    entry = yaml.safe_load((root / "registry" / "repo-hooks.yaml").read_text(encoding="utf-8"))
    if repo_git.under_any(entry["catalog"], missing):
        return None
    catalog = json.loads((root / entry["catalog"]).read_text(encoding="utf-8"))
    return {hook["id"]: hook["distributable"] for hook in catalog["hooks"]}


def find_errors(root: Path, missing: set[str]) -> list[str]:
    skills, partial = distributed_skills(root, missing)
    hooks = hook_catalog(root, missing)
    distributed = {rel for paths in skills.values() for rel in paths}
    errors: list[str] = []

    for skill_md in find_skill_md_files(root):
        frontmatter = read_frontmatter(skill_md)
        meta = frontmatter.data.get("meta") if frontmatter else None
        if not isinstance(meta, dict):
            continue
        rel = skill_md.relative_to(root).as_posix()
        needs: dict[str, tuple[str, ...]] = {}
        for field in FIELDS:
            if field in meta and not isinstance(meta[field], str):
                errors.append(f"{rel}: meta.{field} must be a comma-separated string or none")
            needs[field] = split_meta_csv(meta.get(field))
        if not any(needs.values()):
            continue
        if rel not in distributed:
            errors.append(
                f"{rel}: declares {' / '.join(f for f in FIELDS if needs[f])}, but the skill "
                "is not distributed through ai-tools.yaml"
            )
            continue

        for name in needs["needs_skills"]:
            paths = skills.get(name, [])
            if rel in paths:
                errors.append(f"{rel}: needs_skills names the skill itself ({name!r})")
            elif len(paths) > 1:
                errors.append(f"{rel}: needs_skills {name!r} is ambiguous: {', '.join(paths)}")
            elif not paths and not partial:
                errors.append(
                    f"{rel}: needs_skills {name!r} is not a skill distributed through ai-tools.yaml"
                )
        for hook in needs["needs_hooks"]:
            if hooks is None:
                break
            if hook not in hooks:
                errors.append(f"{rel}: needs_hooks {hook!r} is not in the hook catalog")
            elif not hooks[hook]:
                errors.append(f"{rel}: needs_hooks {hook!r} is not distributable")
    return errors


def main() -> int:
    errors = find_errors(REPO_ROOT, repo_git.missing_submodules(REPO_ROOT))
    if not errors:
        return 0
    print("SKILL.md declares needs that skill-tools cannot install:", file=sys.stderr)
    for error in errors:
        print(f"  - {error}", file=sys.stderr)
    print("See maintenance/docs/skill-meta-fields.md for what to write there.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
