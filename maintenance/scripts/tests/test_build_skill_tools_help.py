"""release/build_skill_tools_help.py and check/check_skill_tools_help.py on a throwaway git repo.

The repository holds a registered ``tools/skill-tools`` directly (no submodule), so
the hook origin is the repository itself (``"."``). The real generator is replaced
by a stub that writes the version of the working-tree ``pyproject.toml``, the way
``skill_tools.cli.help_doc`` does.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import precommit.__main__ as precommit  # noqa: E402
from check import check_skill_tools_help as check  # noqa: E402
from release import build_skill_tools_help as help_doc  # noqa: E402
from release import bump_tool_versions  # noqa: E402

TOOL = "tools/skill-tools"
PAGE = f"{TOOL}/docs/cli-reference.md"


def git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout


def pyproject(version: str) -> str:
    return f'[project]\nname = "skill-tools"\nversion = "{version}"\n'


def stub_page(repo: Path) -> str:
    data = tomllib.loads((repo / TOOL / "pyproject.toml").read_text(encoding="utf-8"))
    version = data["project"]["version"]
    help_text = (repo / TOOL / "skill_tools" / "cli.py").read_text(encoding="utf-8")
    return f"# ref\n\n> 生成物。生成元: skill-tools {version}。\n\n{help_text}"


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for name in ("GIT_INDEX_FILE", "GIT_DIR", "GIT_WORK_TREE"):
        monkeypatch.delenv(name, raising=False)
    git(tmp_path, "init", "-q", "-b", "work")
    git(tmp_path, "config", "user.email", "t@example.com")
    git(tmp_path, "config", "user.name", "t")
    git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "registry").mkdir()
    (tmp_path / "registry" / "repo-tools.yaml").write_text(
        f"tools:\n  skill-tools: {{path: {TOOL}}}\n", encoding="utf-8"
    )
    (tmp_path / TOOL / "skill_tools").mkdir(parents=True)
    (tmp_path / TOOL / "docs").mkdir()
    (tmp_path / TOOL / "pyproject.toml").write_text(pyproject("0.1.0"), encoding="utf-8")
    (tmp_path / TOOL / "skill_tools" / "cli.py").write_text("help v1\n", encoding="utf-8")
    (tmp_path / PAGE).write_text(stub_page(tmp_path), encoding="utf-8")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "init")

    for module in (help_doc, bump_tool_versions):
        monkeypatch.setattr(module, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(
        bump_tool_versions, "REPO_TOOLS_YAML_PATH", tmp_path / "registry" / "repo-tools.yaml"
    )
    monkeypatch.setattr(help_doc, "render_page", lambda: stub_page(tmp_path))
    monkeypatch.setenv("PRECOMMIT_ORIGIN", ".")
    return tmp_path


def change_help(repo: Path, text: str = "help v2\n") -> None:
    (repo / TOOL / "skill_tools" / "cli.py").write_text(text, encoding="utf-8")
    git(repo, "add", f"{TOOL}/skill_tools/cli.py")


def stage_version(repo: Path, version: str) -> None:
    (repo / TOOL / "pyproject.toml").write_text(pyproject(version), encoding="utf-8")
    git(repo, "add", f"{TOOL}/pyproject.toml")


def staged(repo: Path) -> list[str]:
    return git(repo, "diff", "--cached", "--name-only").split()


def test_version_change_regenerates_and_stages_the_page(repo: Path) -> None:
    change_help(repo)
    stage_version(repo, "0.1.1")

    assert help_doc.preflight_errors([]) == []
    assert help_doc.main([]) == 0

    assert PAGE in staged(repo)
    index_page = git(repo, "show", f":{PAGE}")
    assert "skill-tools 0.1.1" in index_page and "help v2" in index_page
    assert check.errors() == []


def test_unchanged_version_leaves_the_page_alone(repo: Path) -> None:
    change_help(repo)
    before = (repo / PAGE).read_bytes()

    assert help_doc.main([]) == 0

    assert PAGE not in staged(repo)
    assert (repo / PAGE).read_bytes() == before


def test_other_origin_does_nothing(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(help_doc.repo_git, "in_origin", lambda *_: False)
    change_help(repo)
    stage_version(repo, "0.1.1")

    assert help_doc.preflight_errors([]) == []
    assert help_doc.main([]) == 0
    assert PAGE not in staged(repo)


@pytest.mark.parametrize(
    ("dirty", "reported"),
    [
        (PAGE, PAGE),
        (f"{TOOL}/skill_tools/cli.py", f"{TOOL}/skill_tools "),
        (f"{TOOL}/pyproject.toml", f"{TOOL}/pyproject.toml"),
    ],
)
def test_preflight_refuses_unstaged_inputs(repo: Path, dirty: str, reported: str) -> None:
    change_help(repo)
    stage_version(repo, "0.1.1")
    path = repo / dirty
    path.write_text(path.read_text(encoding="utf-8") + "# unstaged\n", encoding="utf-8")

    errors = help_doc.preflight_errors([])

    assert len(errors) == 1 and errors[0].startswith(reported) and "unstaged" in errors[0]


def test_preflight_counts_a_planned_bump_as_a_version_change(repo: Path) -> None:
    change_help(repo)
    (repo / PAGE).write_text("hand edit\n", encoding="utf-8")
    manifest = help_doc.tool_manifest()
    assert manifest is not None

    assert help_doc.preflight_errors([]) == []  # no bump planned, version unchanged
    assert PAGE in help_doc.preflight_errors([manifest])[0]


def test_preflight_refuses_a_temporary_index(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    change_help(repo)
    stage_version(repo, "0.1.1")
    monkeypatch.setattr(help_doc.repo_git, "temporary_hook_index", lambda: True)

    errors = help_doc.preflight_errors([])

    assert len(errors) == 1 and "path-limited commit" in errors[0]


def test_precommit_preflight_runs_the_help_doc_checks(repo: Path) -> None:
    change_help(repo)
    stage_version(repo, "0.1.1")
    (repo / PAGE).write_text("hand edit\n", encoding="utf-8")
    selected = [t for t in precommit.FIX_TASKS if t.name == "skill-tools-help-doc"]

    errors = precommit.preflight(selected)

    assert any(PAGE in error for error in errors)


def test_outside_a_hook_regenerates_without_staging(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # `precommit fix --all` (CI) and manual runs: no origin, no version comparison.
    monkeypatch.delenv("PRECOMMIT_ORIGIN")
    (repo / TOOL / "skill_tools" / "cli.py").write_text("help v2\n", encoding="utf-8")

    assert help_doc.main([]) == 0

    assert "help v2" in (repo / PAGE).read_text(encoding="utf-8")
    assert staged(repo) == []
    assert git(repo, "diff", "--name-only").split() == [PAGE, f"{TOOL}/skill_tools/cli.py"]


def test_check_reports_a_page_for_another_version(repo: Path) -> None:
    stage_version(repo, "0.2.0")

    found = check.errors()

    assert len(found) == 1 and "skill-tools 0.1.0" in found[0] and "0.2.0" in found[0]
    assert check.main([]) == 1


def test_page_version_parses_the_header() -> None:
    assert (
        help_doc.page_version("> 生成物。手編集しない。生成元: skill-tools 0.18.2。`x`") == "0.18.2"
    )
    assert help_doc.page_version("no header") is None


def test_help_doc_runs_after_the_version_bump() -> None:
    names = [t.name for t in precommit.FIX_TASKS]
    task = precommit.FIX_TASKS[names.index("skill-tools-help-doc")]
    assert names.index("tool-version-bump") < names.index("skill-tools-help-doc")
    assert task.after == ("tool-version-bump",)
    assert "skill-tools-help-check" in {t.name for t in precommit.CHECK_TASKS}
