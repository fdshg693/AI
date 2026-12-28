"""Single pre-commit entry for the maintenance/scripts Python jobs.

lefthook used to start one `just` -> `powershell` -> `uv run python` chain per
job (~1s of process startup each, ~15 jobs). This runs the same modules
in-process instead, in a fixed dependency order:

    preflight — plan the fix writes and refuse unsafe ones before any fix job
                writes (lefthook runs it as its own piped job before the fix stage)
    fix       — the preflight checks, then SKILL.md meta defaults -> generated
                catalogs/marketplaces (CATALOG.md stages itself) -> tool manifest
                version bumps ->
                skill-tools CLI reference page (when its version changed) ->
                maintenance/docs/index.md list (all write files; lefthook
                re-stages them)
    lock      — relock and stage the umbrella's uv.lock after a pointer update or a
                root pyproject.toml change (its own piped job after the fix stage;
                does nothing with --all, where CI runs `uv lock --check` instead)
    check     — read-only checks (SKILL.md version bump, a skill's CHANGELOG.md, needs_* names,
                repo-tools consistency,
                local config files tracked/ignored, retired model IDs in staged
                files, device-setup.yaml coverage, duplicate YAML keys and
                registry list order, skill-tools CLI reference version,
                format of the staged plans, links broken by the staged change)

Inside a hook, ``--origin`` names the repository being committed (just passes
its invocation directory). Tasks read only that repository's staged files and
write only into it; it is exported as ``PRECOMMIT_ORIGIN`` for the task modules
(see repo_git). The umbrella's aggregate generators (``umbrella_only``) run only
when the umbrella is the origin, and only when the submodules they read are at
the staged gitlink with nothing uncommitted.

Each task still runs only when a staged path matches its globs (the same globs
lefthook used per job). `--all` ignores the staged list and the origin and runs
every task over every repository, e.g. for CI or a manual regeneration.

Run via `just --justfile maintenance/scripts/justfile precommit-preflight|precommit-fix|precommit-lock|precommit-check`.
"""

from __future__ import annotations

import argparse
import importlib
import os
import sys
import time
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import repo_git
from release import sync_uv_lock

REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class Task:
    name: str
    module: str
    globs: tuple[str, ...]
    # Tasks whose outputs this one reads: if any of them ran, this one runs too.
    after: tuple[str, ...] = ()
    # How to call the module's main(): "none" -> main(), "argv" -> main([module]),
    # "list" -> main([*args]) (argparse mains that would otherwise read sys.argv).
    call: str = "none"
    # Arguments for call="list".
    args: tuple[str, ...] = ()
    # Writes umbrella outputs from the submodules' working trees: runs only when
    # the umbrella is the origin, after the submodule freshness check.
    umbrella_only: bool = False


SKILL_MD = ("**/SKILL.md",)
# Submodule gitlinks as staged in the umbrella by a pointer update. The files
# inside were already handled by the submodule's own pre-commit; the umbrella
# only refreshes the aggregate outputs it owns (marketplaces, skill-catalog.json).
GITLINKS = ("skills", "tools", "agent-compat", "workflow", "chat-skills")

FIX_TASKS = (
    # SKILL.md meta defaults first: the catalog generators below read the frontmatter.
    Task("skill-versions", "skill.set.set_skill_versions", SKILL_MD),
    Task("skill-descriptions", "skill.set.set_skill_descriptions", SKILL_MD),
    Task("skill-tags", "skill.set.set_skill_tags", SKILL_MD),
    Task(
        "marketplace",
        "plugin_meta.generate.generate_marketplace",
        ("**/.claude-plugin/plugin.json", "registry/ai-tools.yaml", *GITLINKS),
        umbrella_only=True,
    ),
    Task(
        "codex-marketplace",
        "plugin_meta.generate.generate_codex_marketplace",
        ("**/.codex-plugin/plugin.json", "registry/ai-tools.yaml", *GITLINKS),
        umbrella_only=True,
    ),
    Task(
        "copilot-marketplace",
        "plugin_meta.generate.generate_copilot_marketplace",
        ("**/plugin.json", "registry/ai-tools.yaml", *GITLINKS),
        umbrella_only=True,
    ),
    Task(
        # Gitignored output: refreshing it never adds files to the commit.
        "workspace-copies",
        "plugin_meta.generate.generate_workspace_copies",
        ("skills/plugins/ai-tools-knowledge/**", "registry/ai-tools.yaml", *GITLINKS),
        umbrella_only=True,
    ),
    Task(
        "skill-catalog",
        "plugin_meta.generate.generate_skill_catalog",
        ("**/skills/**", ".claude-plugin/marketplace.json", "registry/ai-tools.yaml", *GITLINKS),
        after=("marketplace",),
        umbrella_only=True,
    ),
    Task(
        "skills-catalog-md",
        "plugin_meta.generate.generate_skills_catalog_md",
        ("**/skills/**", "registry/ai-tools.yaml"),
    ),
    Task(
        "readme-tools-section",
        "plugin_meta.generate.generate_readme_tools_section",
        ("registry/ai-tools.yaml",),
        umbrella_only=True,
    ),
    Task(
        # Reads only registry/device-setup.yaml, so no submodule freshness check.
        "device-setup-doc",
        "plugin_meta.generate.generate_device_setup_doc",
        ("registry/device-setup.yaml", "docs/integrations/device-setup.md"),
    ),
    Task(
        "skills-plugin-index",
        "plugin_meta.generate.generate_skills_plugin_index",
        (),  # Explicit generation or CI --all; hooks validate without writing across repositories.
        umbrella_only=True,
    ),
    Task(
        "registry-compat",
        "plugin_meta.generate.generate_registry_compat",
        (
            "registry/*.yaml",
            # A hand edit of a root copy is overwritten from registry/.
            "ai-tools.yaml",
            "repo-tools.yaml",
            "repo-hooks.yaml",
        ),
        umbrella_only=True,
    ),
    Task(
        # Every submodule that holds a tool registered in repo-tools.yaml.
        "tool-version-bump",
        "release.bump_tool_versions",
        ("tools/**", "agent-compat/**", "workflow/**"),
        call="list",
    ),
    Task(
        # Regenerates and stages tools/skill-tools/docs/cli-reference.md when the
        # skill-tools version changes in the index (after the bump above).
        "skill-tools-help-doc",
        "release.build_skill_tools_help",
        ("tools/**",),
        after=("tool-version-bump",),
        call="list",
    ),
    Task(
        "maintenance-docs-index",
        "okf_docs.generate_maintenance_docs_index",
        ("maintenance/docs/*.md",),
        call="list",
    ),
)

LOCK_TASKS = (
    Task(
        "uv-lock",
        "release.sync_uv_lock",
        ("pyproject.toml", *sync_uv_lock.member_submodules(REPO_ROOT)),
        umbrella_only=True,
    ),
)

CHECK_TASKS = (
    Task(
        "skill-version-bump-check",
        "skill.check.check_skill_version_bump",
        SKILL_MD,
        call="argv",
    ),
    Task(
        # The releases that `skill-tools skills update` reads. Either file can break them.
        "skill-changelog-check",
        "skill.check.check_skill_changelog",
        ("**/CHANGELOG.md", *SKILL_MD),
        call="list",
    ),
    Task(
        "skill-repo-tools-check",
        "skill.check.check_skill_repo_tools",
        (
            "**/SKILL.md",
            "registry/repo-tools.yaml",
            "tools/**/pyproject.toml",
            "tools/**/package.json",
            "agent-compat/**/pyproject.toml",
            "workflow/**/pyproject.toml",
        ),
        call="argv",
    ),
    Task(
        # Skills and hooks that skill-tools installs together with a skill or a template.
        "skill-needs-check",
        "skill.check.check_needs",
        (
            "**/SKILL.md",
            "registry/ai-tools.yaml",
            "registry/repo-hooks.yaml",
            "registry/repo-templates.yaml",
            "registry/repo-tools.yaml",
            "agent-compat/**/generated/catalog.json",
            "templates/core/*/template.toml",
            *GITLINKS,
            "templates",
        ),
    ),
    Task(
        "repo-tool-relations-check",
        "skill.check.check_repo_tool_relations",
        (
            "**/SKILL.md",
            "registry/repo-tools.yaml",
            "tools/**/pyproject.toml",
            "tools/**/package.json",
            "agent-compat/**/pyproject.toml",
            "workflow/**/pyproject.toml",
        ),
        call="argv",
    ),
    Task(
        # Checks the whole index of every repository, not the staged diff: a
        # .gitignore edit, an example rename or a new config file can each change
        # the result, so it runs on every commit.
        "local-configs-check",
        "check.check_local_configs",
        ("**",),
        call="list",
    ),
    Task(
        # Retired model IDs (registry/models.yaml) in the origin's staged files.
        # Not umbrella_only: retired IDs most often come in through a submodule.
        "model-refs-check",
        "check.check_model_refs",
        ("**",),
        call="list",
        args=("--staged",),
    ),
    Task(
        # Everything that may need a device setting is listed in device-setup.yaml.
        "device-setup-check",
        "check.check_device_setup",
        (
            "registry/*.yaml",
            "docs/integrations/device-setup.md",
            "**/SKILL.md",
            "infra/**",
            "agent-compat/**/generated/catalog.json",
            *GITLINKS,
            "infra",
        ),
        call="list",
    ),
    Task(
        # Duplicate mapping keys in the staged YAML, and the order of the registry lists.
        "yaml-keys-check",
        "check.check_yaml_keys",
        ("**/*.yaml", "**/*.yml"),
        call="list",
    ),
    Task(
        # The version in the staged page's header matches the staged pyproject.toml.
        "skill-tools-help-check",
        "check.check_skill_tools_help",
        ("tools/skill-tools/**",),
        call="list",
    ),
    Task(
        # Lints only the plans the staged files belong to (plans/lint_plans.py --only), in
        # the umbrella and in a submodule. templates/core/plans is not a plan folder.
        "plans-check",
        "check.check_plans",
        ("plans/**", "*/plans/**"),
        call="list",
    ),
    Task(
        # Links that the staged change breaks. Runs on every commit: deleting or moving
        # any file, not only a document, can break a link in a file that is not staged.
        "text-links-check",
        "check.check_text_links",
        ("**",),
        call="list",
    ),
)

PHASES = {
    "preflight": FIX_TASKS + LOCK_TASKS,
    "fix": FIX_TASKS,
    "lock": LOCK_TASKS,
    "check": CHECK_TASKS,
}
SKILL_FIXERS = ("skill-versions", "skill-descriptions", "skill-tags")


def staged_files(origin: str) -> list[PurePosixPath]:
    try:
        staged = repo_git.staged_in_origin(REPO_ROOT, origin, include_deleted=True)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        raise SystemExit(1) from exc
    return [PurePosixPath(line) for line in staged]


def matches(task: Task, paths: list[PurePosixPath]) -> bool:
    return any(path.full_match(glob) for path in paths for glob in task.globs)


def select(
    tasks: tuple[Task, ...], paths: list[PurePosixPath] | None, origin: str | None = None
) -> list[Task]:
    """Tasks to run: all of them for ``--all`` (paths None), else those the staged paths hit.

    With an ``origin`` other than the umbrella, ``umbrella_only`` tasks never run.
    """
    if paths is None:
        return list(tasks)
    selected: list[Task] = []
    names: set[str] = set()
    for task in tasks:
        if task.umbrella_only and origin not in (None, repo_git.UMBRELLA):
            continue
        if matches(task, paths) or names.intersection(task.after):
            selected.append(task)
            names.add(task.name)
    return selected


def _skill_fixes_needed() -> list[str]:
    """Staged SKILL.md files of the origin that the meta-default fixers would rewrite."""
    from skill.util.skill_frontmatter import read_frontmatter, target_skill_md_files
    from skill.util.skill_meta_description import has_description
    from skill.util.skill_meta_tag import has_tag
    from skill.util.skill_meta_version import has_version

    needed: list[str] = []
    for path in target_skill_md_files(REPO_ROOT):
        frontmatter = read_frontmatter(path)
        if frontmatter is None:
            continue
        data = frontmatter.data
        if not (has_version(data) and has_description(data) and has_tag(data)):
            needed.append(path.relative_to(REPO_ROOT).as_posix())
    return needed


def preflight(selected: list[Task]) -> list[str]:
    """Reasons the selected fix and lock tasks must not write (empty when they may).

    Runs before any fix task writes, so a refusal leaves every index and
    working tree as it was. Expects ``PRECOMMIT_ORIGIN`` to be set.
    """
    names = {task.name for task in selected}
    errors: list[str] = []
    inputs: set[str] = set()
    if any(task.umbrella_only and task.name != "uv-lock" for task in selected):
        inputs.update(GITLINKS)
    if "uv-lock" in names:
        inputs.update(sync_uv_lock.member_submodules(REPO_ROOT))
    if inputs:
        stale = repo_git.submodule_freshness_errors(REPO_ROOT, tuple(sorted(inputs)))
        if stale:
            errors.extend(stale)
            errors.append(
                "umbrella generators and uv lock read the submodules' working trees: commit or stash "
                "the submodule changes, `git add <submodule>` in the umbrella, then commit again"
            )
    if "uv-lock" in names:
        try:
            errors.extend(sync_uv_lock.preflight_errors(REPO_ROOT))
        except RuntimeError as exc:
            errors.append(str(exc))
    if names.intersection(("tool-version-bump", "skill-tools-help-doc")):
        from release import build_skill_tools_help, bump_tool_versions

        try:
            bumps = (
                bump_tool_versions.plan(bump_tool_versions.staged_files())
                if "tool-version-bump" in names
                else []
            )
            errors.extend(bump_tool_versions.preflight_errors(bumps))
            if "skill-tools-help-doc" in names:
                errors.extend(build_skill_tools_help.preflight_errors(bumps))
        except RuntimeError as exc:  # ToolVersionError or a failed git call
            errors.append(str(exc))
    if "skills-catalog-md" in names:
        from plugin_meta.generate import generate_skills_catalog_md

        try:
            errors.extend(
                generate_skills_catalog_md.preflight_errors(os.environ[repo_git.ORIGIN_ENV])
            )
        except RuntimeError as exc:
            errors.append(str(exc))
    if repo_git.temporary_hook_index() and names.intersection(SKILL_FIXERS):
        needed = _skill_fixes_needed()
        if needed:
            errors.append(
                f"{', '.join(needed)} need meta defaults, which a path-limited commit "
                "(git commit -- <path>) cannot record in the real index; stage the files "
                "and commit without paths"
            )
    return errors


def invoke(task: Task) -> int:
    try:
        main: Callable[..., int | None] = importlib.import_module(task.module).main
        if task.call == "argv":
            result = main([task.module])
        elif task.call == "list":
            result = main(list(task.args))
        else:
            result = main()
    except SystemExit as exc:
        if exc.code is None or exc.code == 0:
            return 0
        if isinstance(exc.code, str):
            print(exc.code, file=sys.stderr)
            return 1
        return int(exc.code)
    except Exception:  # noqa: BLE001 - one broken task must not skip the others
        traceback.print_exc()
        return 1
    return result or 0


def run(tasks: list[Task]) -> int:
    failed: list[str] = []
    for task in tasks:
        started = time.perf_counter()
        code = invoke(task)
        elapsed = time.perf_counter() - started
        status = "ok" if code == 0 else f"FAILED ({code})"
        print(f"[precommit] {task.name}: {status} in {elapsed:.2f}s", flush=True)
        if code != 0:
            failed.append(task.name)
    if failed:
        print(f"[precommit] failed: {', '.join(failed)}", file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("phase", choices=sorted(PHASES))
    parser.add_argument(
        "--all",
        action="store_true",
        help="run every task over every repository regardless of staged files",
    )
    parser.add_argument(
        "--origin",
        type=Path,
        default=None,
        help="a path inside the repository being committed (default: current directory)",
    )
    args = parser.parse_args(argv)
    if args.all:
        return 0 if args.phase in ("preflight", "lock") else run(select(PHASES[args.phase], None))

    try:
        origin = repo_git.resolve_origin(REPO_ROOT, args.origin or Path.cwd())
    except RuntimeError as exc:
        print(f"[precommit] cannot resolve the committing repository: {exc}", file=sys.stderr)
        return 1
    previous = os.environ.get(repo_git.ORIGIN_ENV)
    os.environ[repo_git.ORIGIN_ENV] = origin
    try:
        selected = select(PHASES[args.phase], staged_files(origin), origin)
        if args.phase in ("preflight", "fix", "lock"):
            errors = preflight(selected)
            if errors:
                for error in errors:
                    print(f"[precommit] preflight: {error}", file=sys.stderr)
                return 1
            if args.phase == "preflight":
                return 0
        return run(selected)
    finally:
        if previous is None:
            os.environ.pop(repo_git.ORIGIN_ENV, None)
        else:
            os.environ[repo_git.ORIGIN_ENV] = previous


if __name__ == "__main__":
    sys.exit(main())
