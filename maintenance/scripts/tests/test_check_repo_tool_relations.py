from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from skill.check.check_repo_tool_relations import find_relation_failures  # noqa: E402

APP = """
[project]
name = "app"
dependencies = ["core[x]"]
[project.scripts]
app = "app:main"
[tool.uv.sources]
core = { workspace = true }
"""
CORE = '[project]\nname = "core"\n'
SCRIPTS = '[project.scripts]\ncore = "core:main"\n'


def make_repo(root: Path, core: str | None) -> None:
    files = {"app": APP} | ({"core": core} if core is not None else {})
    (root / "pyproject.toml").write_text(
        f"[tool.uv.workspace]\nmembers = {list(files)}\n", encoding="utf-8"
    )
    for name, text in files.items():
        (root / name).mkdir()
        (root / name / "pyproject.toml").write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("core", "fails"),
    [
        (CORE, False),  # a library without a command cannot be registered
        (CORE + SCRIPTS, True),
        (None, True),  # not a workspace member: cannot tell, so report it
    ],
)
def test_unregistered_workspace_dependency(tmp_path: Path, core: str | None, fails: bool) -> None:
    make_repo(tmp_path, core)
    failures = find_relation_failures({"app": {"path": "app"}}, tmp_path)
    assert bool(failures) is fails
    if fails:
        assert "'core' is not a registered tool" in failures[0]


def test_registered_library_still_needs_an_edge(tmp_path: Path) -> None:
    make_repo(tmp_path, CORE)
    tools = {"app": {"path": "app"}, "core": {"path": "core"}}
    assert "not declared" in find_relation_failures(tools, tmp_path)[0]
    tools["app"]["requires_tools"] = {"core": "library"}
    assert find_relation_failures(tools, tmp_path) == []
