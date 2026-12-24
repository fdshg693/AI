from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill.check import check_needs as check  # noqa: E402
from skill.util import skill_tool_graph as stg  # noqa: E402


def write_skill(root: Path, folder: str, name: str, meta: str = "") -> None:
    path = root / folder / "SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        f"---\nname: {name}\ndescription: x\nmeta:\n  version: 1.0.0\n{meta}---\n",
        encoding="utf-8",
    )


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry/ai-tools.yaml").write_text(
        "tools:\n  claude-code:\n    plugins:\n"
        "      - {path: skills/p, skills_layout: subdir}\n"
        "      - {path: tools/q, skills_layout: subdir}\n",
        encoding="utf-8",
    )
    (tmp_path / "registry/repo-hooks.yaml").write_text(
        "version: 1\ncatalog: compat/catalog.json\n", encoding="utf-8"
    )
    (tmp_path / "registry/repo-templates.yaml").write_text(
        "version: 1\nroot: templates/core\n", encoding="utf-8"
    )
    (tmp_path / "registry/repo-tools.yaml").write_text(
        "tools:\n  cli: {path: tools/cli}\n", encoding="utf-8"
    )
    (tmp_path / "compat").mkdir()
    hooks = [{"id": "good", "distributable": True}, {"id": "private", "distributable": False}]
    (tmp_path / "compat/catalog.json").write_text(json.dumps({"hooks": hooks}), encoding="utf-8")
    write_skill(tmp_path, "skills/p/skills/base", "base")
    write_skill(tmp_path, "skills/p/skills/dup", "dup")
    write_skill(tmp_path, "tools/q/skills/dup", "dup")
    write_skill(tmp_path, "maintenance/plugin/skills/inner", "inner")
    return tmp_path


@pytest.mark.parametrize(
    ("meta", "expected"),
    [
        ("", None),
        ("  needs_skills: none\n  needs_hooks: none\n", None),
        ("  needs_skills: base\n  needs_hooks: good\n", None),
        ("  needs_skills: dup\n", "ambiguous"),
        ("  needs_skills: inner\n", "not a skill distributed"),
        ("  needs_skills: superpowers:tdd\n", "not a skill distributed"),
        ("  needs_skills: user\n", "itself"),
        ("  needs_skills: [base]\n", "comma-separated string"),
        ("  needs_hooks: private\n", "not distributable"),
        ("  needs_hooks: good (UserPromptExpansion)\n", "not in the hook catalog"),
    ],
)
def test_values(root: Path, meta: str, expected: str | None) -> None:
    write_skill(root, "skills/p/skills/user", "user", meta)

    errors = check.find_errors(root, set())

    if expected is None:
        assert errors == []
    else:
        assert len(errors) == 1
        assert expected in errors[0]


def test_cycles_are_allowed(root: Path) -> None:
    write_skill(root, "skills/p/skills/a", "a", "  needs_skills: b\n")
    write_skill(root, "skills/p/skills/b", "b", "  needs_skills: a\n")
    assert check.find_errors(root, set()) == []


def test_undistributed_skill_must_not_declare_needs(root: Path) -> None:
    write_skill(root, "maintenance/plugin/skills/other", "other", "  needs_skills: base\n")
    (error,) = check.find_errors(root, set())
    assert "is not distributed" in error


def test_names_in_missing_submodules_are_skipped(root: Path) -> None:
    write_skill(
        root, "skills/p/skills/user", "user", "  needs_skills: elsewhere\n  needs_hooks: unknown\n"
    )
    assert check.find_errors(root, {"tools", "compat"}) == []


def write_template(root: Path, bundle: str) -> None:
    path = root / "templates/core/plans/template.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"schema = 1\n{bundle}", encoding="utf-8")


@pytest.mark.parametrize(
    ("bundle", "expected"),
    [
        ("", None),
        ('[bundle]\nskills = ["base"]\nhooks = ["good"]\ntools = ["cli"]\n', None),
        ('[bundle]\nskills = ["dup"]\n', "ambiguous"),
        ('[bundle]\nskills = ["inner"]\n', "not a skill distributed"),
        ('[bundle]\nhooks = ["none"]\n', "not in the hook catalog"),
        ('[bundle]\nhooks = ["private"]\n', "not distributable"),
        ('[bundle]\ntools = ["tools/cli"]\n', "not a key of repo-tools.yaml"),
    ],
)
def test_template_bundles(root: Path, bundle: str, expected: str | None) -> None:
    write_template(root, bundle)
    errors = check.find_errors(root, set())
    assert len(errors) == (0 if expected is None else 1)
    assert expected is None or expected in errors[0]


def test_template_names_in_missing_submodules_are_skipped(root: Path) -> None:
    write_template(root, '[bundle]\nskills = ["elsewhere"]\nhooks = ["unknown"]\n')
    assert check.find_errors(root, {"tools", "compat"}) == []
    assert check.find_errors(root, {"templates"}) == []


def test_graph_walks_needs_skills(root: Path) -> None:
    write_skill(root, "skills/p/skills/n", "n", "  needs_skills: base\n")
    write_skill(root, "skills/p/skills/r", "r", "  requires_skills: base\n")
    write_skill(
        root, "skills/p/skills/both", "both", "  needs_skills: base\n  requires_skills: base\n"
    )
    graph = stg.load_graph(root, tools={})

    hits = stg.impact_from_skill(graph, ("base",))

    assert {hit.name: hit.via for hit in hits} == {
        "n": "needs_skills:base",
        "r": "requires_skills:base",
        "both": "needs_skills+requires_skills:base",
    }
