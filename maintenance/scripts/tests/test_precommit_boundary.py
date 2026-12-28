"""End-to-end pre-commit boundary tests through real `git commit` and lefthook.

Each test builds a throwaway umbrella (a copy of maintenance/scripts and
registry/) with two submodules, ``tools`` (registered tools ``tools/x`` and
``tools/y``) and ``site``, installs trimmed lefthook configs that run the real
``precommit preflight`` / ``precommit fix`` entries, and commits. The cases are
the cross-repository reproductions recorded when the commit-origin boundary
was introduced.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
AI = SCRIPTS.parents[1]
PY = Path(sys.executable).as_posix()  # the hooks run it through sh

pytestmark = pytest.mark.skipif(shutil.which("lefthook") is None, reason="lefthook not installed")

ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PRECOMMIT_"))}
ENV.update(
    LEFTHOOK_QUIET="meta,summary,success,execution_info,skips",
    NO_COLOR="1",
    PYTHONDONTWRITEBYTECODE="1",
)

UMBRELLA_HOOK = """\
pre-commit:
  piped: true
  jobs:
    - name: preflight
      glob: &g ["registry/*.yaml", "site", "tools", "notes/**", "pyproject.toml"]
      run: cd maintenance/scripts && {py} -m precommit preflight --origin "$OLDPWD"
    - name: fix
      group:
        parallel: true
        jobs:
          - name: precommit fix
            glob: *g
            run: cd maintenance/scripts && {py} -m precommit fix --origin "$OLDPWD"
            stage_fixed: true
    - name: uv lock
      glob: ["pyproject.toml", "tools"]
      run: cd maintenance/scripts && {py} -m precommit lock --origin "$OLDPWD"
"""

SUB_HOOK = """\
pre-commit:
  piped: true
  jobs:
    - name: preflight
      run: cd ../maintenance/scripts && {py} -m precommit preflight --origin "$OLDPWD"
    - name: fix
      group:
        parallel: true
        jobs:
          - name: precommit fix
            run: cd ../maintenance/scripts && {py} -m precommit fix --origin "$OLDPWD"
            stage_fixed: true
"""


def git(cwd: Path, *args: str, check: bool = True) -> str:
    result = subprocess.run(
        ["git", "-c", "protocol.file.allow=always", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=ENV,
    )
    if check and result.returncode != 0:
        raise AssertionError(f"git {args} in {cwd}: {result.stderr}{result.stdout}")
    return result.stdout


def configure(repo: Path) -> None:
    for key, value in (
        ("user.email", "t@example.com"),
        ("user.name", "t"),
        ("commit.gpgsign", "false"),
    ):
        git(repo, "config", key, value)


def pyproject(version: str, deps: str = "") -> str:
    return f'[project]\nname = "x"\nversion = "{version}"\ndependencies = [{deps}]\n'


def install_hooks(repo: Path, config: str) -> None:
    (repo / "lefthook.yml").write_text(config.format(py=PY))
    info = Path(git(repo, "rev-parse", "--absolute-git-dir").strip()) / "info"
    info.mkdir(exist_ok=True)
    (info / "exclude").write_text("lefthook.yml\n")
    subprocess.run(
        ["lefthook", "install", "-f"], cwd=repo, env=ENV, capture_output=True, check=True
    )


@pytest.fixture
def root(tmp_path: Path) -> Path:
    upstream = tmp_path / "upstream"
    for name, files in (
        (
            "tools",
            {
                "x/pyproject.toml": pyproject("0.1.0"),
                "x/main.py": "v = 1\n",
                "y/pyproject.toml": pyproject("0.2.0"),
                "y/main.py": "v = 1\n",
            },
        ),
        ("site", {"README.md": "site\n", "notes.txt": "n\n"}),
    ):
        repo = upstream / name
        repo.mkdir(parents=True)
        git(repo, "init", "-q", "-b", "work")
        configure(repo)
        for rel, text in files.items():
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text)
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "init", "--no-verify")

    umbrella = tmp_path / "umbrella"
    umbrella.mkdir()
    git(umbrella, "init", "-q", "-b", "work")
    configure(umbrella)
    shutil.copytree(
        SCRIPTS,
        umbrella / "maintenance" / "scripts",
        ignore=shutil.ignore_patterns("__pycache__", "tests"),
    )
    shutil.copytree(AI / "registry", umbrella / "registry")
    (umbrella / "registry" / "repo-tools.yaml").write_text(
        textwrap.dedent(
            """\
            tools:
              x: {path: tools/x}
              y: {path: tools/y}
            """
        )
    )
    (umbrella / "notes").mkdir()
    (umbrella / "notes" / "a.md").write_text("a\n")
    git(umbrella, "add", ".")
    for name in ("tools", "site"):
        git(umbrella, "submodule", "add", "-q", str(upstream / name), name)
    git(umbrella, "commit", "-q", "-m", "init", "--no-verify")
    install_hooks(umbrella, UMBRELLA_HOOK)
    for name in ("tools", "site"):
        sub = umbrella / name
        git(sub, "switch", "-q", "work")
        configure(sub)
        install_hooks(sub, SUB_HOOK)
    return umbrella


def commit(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "commit", "-q", "-m", "test", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=ENV,
    )


def status(repo: Path) -> str:
    return git(repo, "status", "--porcelain", "--ignore-submodules=all")


def version(repo: Path, rev: str, rel: str) -> str:
    text = git(repo, "show", f"{rev}:{rel}") if rev is not None else (repo / rel).read_text()
    return next(line for line in text.splitlines() if line.startswith("version"))


def snapshot(root: Path) -> dict[str, object]:
    tools = root / "tools"
    return {
        "umbrella": status(root),
        "tools": status(tools),
        "site": status(root / "site"),
        "tools-index": git(tools, "ls-files", "-s"),
        "tools-files": {
            rel: (tools / rel).read_bytes()
            for rel in ("x/pyproject.toml", "y/pyproject.toml")
            if (tools / rel).exists()
        },
    }


# --- writes stay in the committing repository ----------------------------


def stage_other_tool(root: Path) -> None:
    (root / "tools/y/main.py").write_text("v = 2\n")
    git(root / "tools", "add", "y/main.py")


def test_submodule_commit_leaves_other_repositories_alone(root: Path) -> None:
    stage_other_tool(root)
    (root / "site/notes.txt").write_text("n2\n")
    git(root / "site", "add", "notes.txt")
    before = snapshot(root)

    result = commit(root / "site")

    assert result.returncode == 0, result.stdout + result.stderr
    after = snapshot(root)
    assert after["tools"] == before["tools"]
    assert after["tools-index"] == before["tools-index"]
    assert after["tools-files"] == before["tools-files"]
    assert after["umbrella"] == before["umbrella"]


def test_umbrella_commit_does_not_bump_tools_in_a_submodule(root: Path) -> None:
    stage_other_tool(root)
    (root / "notes/a.md").write_text("a2\n")
    git(root, "add", "notes/a.md")
    before = snapshot(root)

    result = commit(root)

    assert result.returncode == 0, result.stdout + result.stderr
    after = snapshot(root)
    assert after["tools-index"] == before["tools-index"]
    assert after["tools-files"] == before["tools-files"]


def test_skill_fixers_only_touch_staged_files_of_the_origin(root: Path) -> None:
    tools = root / "tools"
    (tools / "s").mkdir()
    (tools / "s/SKILL.md").write_text("---\nname: s\ndescription: d\n---\nbody\n")
    git(tools, "add", "s/SKILL.md")
    git(tools, "commit", "-q", "-m", "skill", "--no-verify")
    site_skill = root / "site/k/SKILL.md"
    site_skill.parent.mkdir()
    site_skill.write_text("---\nname: k\ndescription: d\n---\nbody\n")
    git(root / "site", "add", "k/SKILL.md")

    result = commit(root / "site")

    assert result.returncode == 0, result.stdout + result.stderr
    assert (tools / "s/SKILL.md").read_text() == "---\nname: s\ndescription: d\n---\nbody\n"
    assert status(tools) == ""
    committed = git(root / "site", "show", "HEAD:k/SKILL.md")
    assert "version:" in committed and "tag:" in committed


# --- tool version bump: index-based decision and safe stops ---------------


def test_normal_bump_goes_into_the_same_commit(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    git(tools, "add", "x/main.py")

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    assert version(tools, "HEAD", "x/pyproject.toml") == 'version = "0.1.1"'
    assert status(tools) == ""


def test_commit_all_bumps(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")

    result = commit(tools, "-a")

    assert result.returncode == 0, result.stdout + result.stderr
    assert version(tools, "HEAD", "x/pyproject.toml") == 'version = "0.1.1"'


def test_unstaged_manifest_change_stops_before_writing(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    git(tools, "add", "x/main.py")
    edited = pyproject("0.1.0", '"requests"')
    (tools / "x/pyproject.toml").write_text(edited)
    head = git(tools, "rev-parse", "HEAD")
    before = snapshot(root)

    result = commit(tools)

    assert result.returncode != 0
    assert "unstaged changes" in result.stdout + result.stderr
    assert git(tools, "rev-parse", "HEAD") == head
    assert snapshot(root) == before
    assert (tools / "x/pyproject.toml").read_text() == edited


def test_manual_bump_only_in_working_tree_stops(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    git(tools, "add", "x/main.py")
    (tools / "x/pyproject.toml").write_text(pyproject("0.2.0"))
    head = git(tools, "rev-parse", "HEAD")

    result = commit(tools)

    assert result.returncode != 0
    assert git(tools, "rev-parse", "HEAD") == head
    assert version(tools, None, "x/pyproject.toml") == 'version = "0.2.0"'
    assert version(tools, "", "x/pyproject.toml") == 'version = "0.1.0"'


def test_staged_manual_bump_is_respected(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    (tools / "x/pyproject.toml").write_text(pyproject("1.0.0"))
    git(tools, "add", "x")

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    assert version(tools, "HEAD", "x/pyproject.toml") == 'version = "1.0.0"'


def test_partially_staged_manifest_keeps_unstaged_hunk_out(root: Path) -> None:
    # lefthook hides the unstaged part of a partially staged file during the hook.
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    staged = '[project]\nname = "x"\ndescription = "d"\nversion = "0.1.0"\ndependencies = []\n'
    (tools / "x/pyproject.toml").write_text(staged)
    git(tools, "add", "x/main.py", "x/pyproject.toml")
    (tools / "x/pyproject.toml").write_text(staged.replace("[]", '["requests"]'))

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    committed = git(tools, "show", "HEAD:x/pyproject.toml")
    assert 'version = "0.1.1"' in committed and 'description = "d"' in committed
    assert "requests" not in committed
    assert "requests" in (tools / "x/pyproject.toml").read_text()


def test_path_limited_commit_stops_when_a_bump_is_needed(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    (tools / "y/main.py").write_text("v = 2\n")
    git(tools, "add", "y/main.py")
    head = git(tools, "rev-parse", "HEAD")

    result = commit(tools, "--", "x/main.py")

    assert result.returncode != 0
    assert "path-limited commit" in result.stdout + result.stderr
    assert git(tools, "rev-parse", "HEAD") == head
    assert version(tools, "", "x/pyproject.toml") == 'version = "0.1.0"'
    assert version(tools, None, "x/pyproject.toml") == 'version = "0.1.0"'


# --- umbrella aggregate generators read only fresh submodules -------------


def stage_registry_change(root: Path) -> None:
    # Selects the umbrella_only generators (marketplaces, README section, ...).
    registry = root / "registry/ai-tools.yaml"
    text = registry.read_text(encoding="utf-8")
    registry.write_text(text + "\n# touched\n", encoding="utf-8")
    git(root, "add", "registry/ai-tools.yaml")


def test_umbrella_generators_stop_on_an_uncommitted_submodule(root: Path) -> None:
    (root / "tools/x/main.py").write_text("v = 2\n")  # uncommitted in tools
    stage_registry_change(root)
    before = status(root)
    head = git(root, "rev-parse", "HEAD")

    result = commit(root)

    assert result.returncode != 0
    assert "tools: has uncommitted or untracked changes" in result.stdout + result.stderr
    assert git(root, "rev-parse", "HEAD") == head
    assert status(root) == before


def test_umbrella_generators_stop_on_an_unstaged_pointer(root: Path) -> None:
    tools = root / "tools"
    (tools / "x/main.py").write_text("v = 2\n")
    git(tools, "commit", "-q", "-am", "ahead", "--no-verify")
    stage_registry_change(root)

    result = commit(root)

    assert result.returncode != 0
    assert "tools: HEAD is not the gitlink staged" in result.stdout + result.stderr


def test_umbrella_generators_may_run_when_submodules_are_fresh(root: Path) -> None:
    # Only the preflight: this trimmed umbrella cannot feed the marketplace generators
    # themselves. The same change is refused in the two tests above.
    stage_registry_change(root)

    result = subprocess.run(
        [PY, "-m", "precommit", "preflight", "--origin", str(root)],
        cwd=root / "maintenance/scripts",
        env=ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    assert result.returncode == 0, result.stdout + result.stderr


# --- uv.lock is relocked and staged by the umbrella commit ----------------


WORKSPACE = '[tool.uv.workspace]\nmembers = ["tools/x"]\n'
# Valid but without the member, like a leftover of a manual `uv run`.
STALE_LOCK = 'version = 1\nrequires-python = ">=3.13"\n'


def stage_workspace(root: Path) -> None:
    # The root pyproject.toml selects only uv-lock here; a gitlink would also start
    # the marketplace generators.
    (root / "pyproject.toml").write_text(WORKSPACE)
    git(root, "add", "pyproject.toml")


def test_uv_lock_goes_into_the_umbrella_commit(root: Path) -> None:
    stage_workspace(root)
    (root / "uv.lock").write_text(STALE_LOCK)

    result = commit(root)

    assert result.returncode == 0, result.stdout + result.stderr
    assert '= "tools/x" }' in git(root, "show", "HEAD:uv.lock")
    assert status(root) == ""


def test_uv_lock_stops_when_a_member_submodule_is_not_checked_out(root: Path) -> None:
    stage_workspace(root)
    git(root, "submodule", "deinit", "-q", "-f", "tools")
    head = git(root, "rev-parse", "HEAD")

    result = commit(root)

    assert result.returncode != 0
    assert "tools: not checked out" in result.stdout + result.stderr
    assert git(root, "rev-parse", "HEAD") == head
    assert not (root / "uv.lock").exists()


# --- CATALOG.md is regenerated and staged by its repository's commit ------


CATALOG = "_plugin/p/skills/CATALOG.md"


def skill_md(name: str, description: str = "d") -> str:
    return (
        f"---\nname: {name}\ndescription: {description}\n"
        "meta:\n  version: 0.0.1\n  description: m\n  tag: []\n---\nbody\n"
    )


def write_skill(root: Path, name: str, description: str = "d") -> str:
    """Write a SKILL.md of the plugin tools/_plugin/p; return its path inside tools."""
    rel = f"_plugin/p/skills/{name}/SKILL.md"
    path = root / "tools" / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(skill_md(name, description))
    return rel


def generate_catalogs(root: Path) -> None:
    """What a manual ``just skills-catalog-md`` does."""
    subprocess.run(
        [PY, "-m", "plugin_meta.generate.generate_skills_catalog_md"],
        cwd=root / "maintenance/scripts",
        env=ENV,
        capture_output=True,
        check=True,
    )


@pytest.fixture
def catalog_root(root: Path) -> Path:
    """The umbrella with a registered plugin in tools: skills a and b, catalog up to date."""
    (root / "registry/ai-tools.yaml").write_text(
        "tools:\n  claude-code:\n    plugins:\n"
        "      - {path: tools/_plugin/p, skills_layout: subdir}\n"
    )
    git(root, "commit", "-q", "-am", "plugin", "--no-verify")
    write_skill(root, "a")
    write_skill(root, "b")
    generate_catalogs(root)
    git(root / "tools", "add", ".")
    git(root / "tools", "commit", "-q", "-m", "skills", "--no-verify")
    return root


def test_catalog_goes_into_the_same_commit(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "add", write_skill(catalog_root, "a", "changed"))
    umbrella = status(catalog_root)

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "description: changed" in git(tools, "show", f"HEAD:{CATALOG}")
    assert status(tools) == ""
    assert status(catalog_root) == umbrella


def test_new_catalog_includes_the_backfilled_meta_defaults(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "rm", "-q", CATALOG)
    git(tools, "commit", "-q", "-m", "no catalog", "--no-verify")
    rel = write_skill(catalog_root, "c")
    (tools / rel).write_text("---\nname: c\ndescription: d\n---\nbody\n")
    git(tools, "add", rel)

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    raw = git(tools, "show", f"HEAD:{rel}").split("---")[1].strip()
    assert "version:" in raw
    assert raw in git(tools, "show", f"HEAD:{CATALOG}")
    assert status(tools) == ""


def test_deleted_skill_leaves_the_catalog(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "rm", "-q", "_plugin/p/skills/a/SKILL.md")

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    catalog = git(tools, "show", f"HEAD:{CATALOG}")
    assert "name: a" not in catalog and "name: b" in catalog
    assert status(tools) == ""


def test_catalog_already_regenerated_in_the_working_tree_is_staged(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "add", write_skill(catalog_root, "a", "changed"))
    generate_catalogs(catalog_root)

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "description: changed" in git(tools, "show", f"HEAD:{CATALOG}")
    assert status(tools) == ""


def test_unstaged_and_untracked_skills_stay_out_of_the_catalog(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "add", write_skill(catalog_root, "a", "changed"))
    write_skill(catalog_root, "b", "unstaged")
    write_skill(catalog_root, "c", "untracked")
    generate_catalogs(catalog_root)  # lists both; generated output is replaced, not refused

    result = commit(tools)

    assert result.returncode == 0, result.stdout + result.stderr
    catalog = git(tools, "show", f"HEAD:{CATALOG}")
    assert "description: changed" in catalog and "name: b" in catalog
    assert "unstaged" not in catalog and "untracked" not in catalog
    assert status(tools).splitlines() == [
        " M _plugin/p/skills/b/SKILL.md",
        "?? _plugin/p/skills/c/",
    ]


def test_hand_edited_unstaged_catalog_stops_before_writing(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    git(tools, "add", write_skill(catalog_root, "a", "changed"))
    edited = (tools / CATALOG).read_text() + "hand edit\n"
    (tools / CATALOG).write_text(edited)
    head, before = git(tools, "rev-parse", "HEAD"), snapshot(catalog_root)

    result = commit(tools)

    assert result.returncode != 0
    assert "CATALOG.md must be regenerated" in result.stdout + result.stderr
    assert git(tools, "rev-parse", "HEAD") == head
    assert snapshot(catalog_root) == before
    assert (tools / CATALOG).read_text() == edited


def test_path_limited_commit_stops_when_the_catalog_changes(catalog_root: Path) -> None:
    tools = catalog_root / "tools"
    rel = write_skill(catalog_root, "a", "changed")
    head, before = git(tools, "rev-parse", "HEAD"), snapshot(catalog_root)

    result = commit(tools, "--", rel)

    assert result.returncode != 0
    assert "path-limited commit" in result.stdout + result.stderr
    assert git(tools, "rev-parse", "HEAD") == head
    assert snapshot(catalog_root) == before
