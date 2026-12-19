"""Check registry/device-setup.yaml: its format, and that nothing was left out.

Every target below must be in some item's ``covers`` or in ``no_setup`` (with a
reason), so "forgot to write it" and "needs nothing" stay distinguishable:

- folders under ``infra/`` (tracked; names starting with ``.`` or ``_`` excluded)
- CLIs in ``registry/repo-tools.yaml``
- distributable hooks in the catalog ``registry/repo-hooks.yaml`` points at
- variables in ``meta.requires_env`` of the skills registered in ``ai-tools.yaml``
- entries of ``registry/local-configs.yaml``

Names that no longer exist, targets in both lists, missing ``doc`` files and
``requires_env`` values that are not variable names are reported too. Targets
inside a submodule that is not checked out are skipped; CI checks them all.

Wired into ``precommit check`` and CI; run manually with
``just --justfile maintenance/scripts/justfile device-setup-check``.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

import repo_git
from plugin_meta.util import device_setup_config as dsc
from skill.util.skill_frontmatter import read_frontmatter

REPO_ROOT = Path(__file__).resolve().parents[3]


@dataclass
class Targets:
    """What exists in the repository, per kind (name -> where it is declared)."""

    names: dict[str, dict[str, str]] = field(
        default_factory=lambda: {kind: {} for kind in dsc.KINDS}
    )
    # Kinds read only in part (a submodule is missing): unknown names are not errors.
    partial: set[str] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)


def _under(path: str, submodules: set[str]) -> bool:
    return any(path == sub or path.startswith(f"{sub}/") for sub in submodules)


def _collect_infra(root: Path, targets: Targets, missing: set[str]) -> None:
    if "infra" in missing:
        targets.partial.add("infra")
        return
    for path in repo_git.tracked_files(root):
        parts = path.split("/")
        if parts[0] == "infra" and len(parts) > 2 and parts[1][0] not in "._":
            targets.names["infra"].setdefault(parts[1], f"infra/{parts[1]}/")


def _collect_hooks(root: Path, targets: Targets, missing: set[str]) -> None:
    entry = yaml.safe_load((root / "registry" / "repo-hooks.yaml").read_text(encoding="utf-8"))
    catalog = entry["catalog"]
    if _under(catalog, missing):
        targets.partial.add("hooks")
        return
    for hook in json.loads((root / catalog).read_text(encoding="utf-8"))["hooks"]:
        if hook["distributable"]:
            targets.names["hooks"][hook["id"]] = catalog


def _collect_env(root: Path, targets: Targets, missing: set[str]) -> None:
    config = yaml.safe_load((root / "registry" / "ai-tools.yaml").read_text(encoding="utf-8"))
    for tool in config["tools"].values():
        for plugin in tool.get("plugins") or []:
            if _under(plugin["path"], missing):
                targets.partial.add("env")
                continue
            base = root / plugin["path"]
            if plugin["skills_layout"] == "subdir":
                base = base / "skills"
            for skill_md in sorted(base.glob("*/SKILL.md")):
                frontmatter = read_frontmatter(skill_md)
                meta = frontmatter.data.get("meta") if frontmatter else None
                value = meta.get("requires_env") if isinstance(meta, dict) else None
                if not isinstance(value, str):
                    continue
                rel = skill_md.relative_to(root).as_posix()
                for name in (part.strip() for part in value.split(",")):
                    if name in ("", "none"):
                        continue
                    if dsc.ENV_NAME_RE.fullmatch(name):
                        targets.names["env"].setdefault(name, rel)
                    else:
                        targets.errors.append(
                            f"{rel}: meta.requires_env has {name!r}, which is not a variable name"
                        )


def collect(root: Path, missing: set[str]) -> Targets:
    targets = Targets()
    _collect_infra(root, targets, missing)
    tools = yaml.safe_load((root / "registry" / "repo-tools.yaml").read_text(encoding="utf-8"))
    for name in tools["tools"]:
        targets.names["tools"][name] = "registry/repo-tools.yaml"
    _collect_hooks(root, targets, missing)
    _collect_env(root, targets, missing)
    local = yaml.safe_load((root / "registry" / "local-configs.yaml").read_text(encoding="utf-8"))
    for entry in local["local_configs"]:
        targets.names["local_configs"][entry["path"]] = "registry/local-configs.yaml"
    return targets


def coverage_errors(setup: dsc.DeviceSetup, targets: Targets) -> list[str]:
    errors = list(targets.errors)
    for kind in dsc.KINDS:
        covered = {n: item.id for item in setup.items for n in item.covers.get(kind, [])}
        excluded: set[str] = set()
        for entry in setup.no_setup:
            if entry.kind != kind:
                continue
            for name in entry.names:
                if name in excluded:
                    errors.append(f"no_setup: {kind} {name!r} is listed twice")
                excluded.add(name)
        for name in sorted(excluded & set(covered)):
            errors.append(f"{covered[name]}: {kind} {name!r} is also in no_setup")
        known = targets.names[kind]
        for name in sorted(set(known) - set(covered) - excluded):
            errors.append(
                f"{kind} {name!r} ({known[name]}) is not listed: add it to an item's "
                "covers, or to no_setup with a reason"
            )
        if kind not in targets.partial:
            for name in sorted((set(covered) | excluded) - set(known)):
                where = covered.get(name, "no_setup")
                errors.append(f"{where}: {kind} {name!r} does not exist (remove or rename it)")
    return errors


def doc_errors(setup: dsc.DeviceSetup, root: Path, missing: set[str]) -> list[str]:
    errors = []
    for item in setup.items:
        path = item.doc.partition("#")[0]
        if not _under(path, missing) and not (root / path).is_file():
            errors.append(f"{item.id}: doc {path} does not exist")
    return errors


def check(root: Path, config_path: Path | None = None) -> list[str]:
    missing = repo_git.missing_submodules(root)
    setup = dsc.load(config_path or root / "registry" / "device-setup.yaml")
    return coverage_errors(setup, collect(root, missing)) + doc_errors(setup, root, missing)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        errors = check(REPO_ROOT, args.config)
    except dsc.DeviceSetupError as exc:
        errors = str(exc).splitlines()
    except (OSError, ValueError, KeyError, yaml.YAMLError, RuntimeError) as exc:
        print(f"check_device_setup: {exc!r}", file=sys.stderr)
        return 1
    if not errors:
        return 0
    print(
        "registry/device-setup.yaml problems (see maintenance/docs/device-setup.md):",
        file=sys.stderr,
    )
    for line in errors:
        print(f"  {line}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
