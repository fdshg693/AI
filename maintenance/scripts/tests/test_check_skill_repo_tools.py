from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill.check import check_skill_repo_tools as check  # noqa: E402


@pytest.mark.parametrize(
    ("requires_install", "unregistered"),
    [
        ('uv tool install --editable "workflow/agentflow-workflows[claude]"', []),
        ("workflow/agentflow-workflows", []),
        ("workflow/unknown", ["workflow/unknown"]),
        (".github/workflows/skill-site.yml", []),
    ],
)
def test_workflow_paths_are_checked_against_the_registry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    requires_install: str,
    unregistered: list[str],
) -> None:
    monkeypatch.setattr(check, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        check,
        "load_repo_tools",
        lambda: {"agentflow-workflows": {"path": "workflow/agentflow-workflows"}},
    )
    skill_md = tmp_path / "SKILL.md"
    skill_md.write_text(
        f"---\nname: x\ndescription: x\nmeta:\n  requires_install: '{requires_install}'\n---\n",
        encoding="utf-8",
    )

    assert check.find_unregistered_tool_paths([skill_md]) == [
        ("SKILL.md", path) for path in unregistered
    ]
