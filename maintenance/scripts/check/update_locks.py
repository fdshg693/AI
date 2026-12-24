"""Update the root lock files within compatible versions (the monthly batch).

``python`` moves ``uv.lock``. The workspace declares only lower bounds, so ``uv lock
--upgrade`` would also take major releases. Instead every locked package is upgraded with an
upper bound (the next major, or the next minor for 0.x; calendar versions have none):
``uv lock --upgrade-package 'openai<3' ...``. Left alone and listed:

- ``monthly_hold.pypi`` in ``registry/versions.yaml``
- packages in ``[tool.uv.exclude-newer-package]``, since the cooldown does not cover them

If a package still crosses its bound, nothing is written and the command fails.

``npm`` moves ``pnpm-lock.yaml`` inside the ranges of the ``package.json`` files, which are not
changed (they live in submodules): ``pnpm update -r --no-save --lockfile-only``, without
``monthly_hold.npm``. The lock file is restored when a held or major version moved.

The cooldown comes from ``pyproject.toml`` and ``pnpm-workspace.yaml``, never from an argument.
``--dry-run`` writes nothing. Run with ``just locks-update python|npm``. See
maintenance/docs/dependency-policy.md.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from packaging.version import InvalidVersion, Version

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "registry" / "versions.yaml"
CALENDAR_MAJOR = 1900  # certifi 2026.7.1: a new year is not a breaking release
TIMEOUT = 300


@dataclass(frozen=True)
class Change:
    name: str
    old: str
    new: str

    def __str__(self) -> str:
        return f"{self.name} {self.old} -> {self.new}"


@dataclass(frozen=True)
class Skipped:
    change: Change
    reason: str

    def __str__(self) -> str:
        return f"{self.change} ({self.reason})"


@dataclass
class Plan:
    updates: list[Change] = field(default_factory=list)
    skipped: list[Skipped] = field(default_factory=list)
    violations: list[Change] = field(default_factory=list)
    arguments: list[str] = field(default_factory=list)


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    # shutil.which: pnpm is a .cmd shim on Windows, which CreateProcess does not find by name.
    executable = shutil.which(command[0])
    if executable is None:
        raise RuntimeError(f"{command[0]} is not on PATH")
    try:
        return subprocess.run(
            [executable, *command[1:]],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(f"{' '.join(command[:3])} timed out after {TIMEOUT} s") from exc


def held_names(ecosystem: str, config: Path = CONFIG_PATH) -> list[str]:
    data = yaml.safe_load(config.read_text(encoding="utf-8"))
    entries = (data.get("monthly_hold") or {}).get(ecosystem) or []
    return [name for entry in entries for name in entry["names"]]


def is_held(name: str, held: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in held)


# --- Python -------------------------------------------------------------------


def upper_bound(version: str) -> str | None:
    """First version that counts as a major update (None for calendar versions)."""
    parsed = Version(version)
    if parsed.major >= CALENDAR_MAJOR:
        return None
    return f"0.{parsed.minor + 1}" if parsed.major == 0 else str(parsed.major + 1)


def crosses(old: str, new: str) -> bool:
    bound = upper_bound(old)
    return bound is not None and Version(new) >= Version(bound)


def locked_versions(lock: str) -> dict[str, str]:
    """Registry packages in uv.lock with their (highest) version."""
    found: dict[str, str] = {}
    for package in tomllib.loads(lock).get("package", []):
        if "registry" not in package.get("source", {}):
            continue
        name, version = package["name"], package["version"]
        if name not in found or Version(version) > Version(found[name]):
            found[name] = version
    return found


_UPDATE_RE = re.compile(r"^Updated? (\S+) (v\S+(?:, v\S+)*) -> (v\S+(?:, v\S+)*)\s*$", re.M)


def _highest(versions: str) -> str:
    return max((v.strip().removeprefix("v") for v in versions.split(",")), key=Version)


def parse_changes(output: str) -> list[Change]:
    """``Update name v1 -> v2`` lines of ``uv lock``; forks keep their highest version."""
    changes = [Change(n, _highest(a), _highest(b)) for n, a, b in _UPDATE_RE.findall(output)]
    return [change for change in changes if change.old != change.new]


def _uv_lock(root: Path, *args: str) -> str:
    result = run(["uv", "lock", *args], root)
    if result.returncode != 0:
        raise RuntimeError(f"uv lock failed:\n{result.stderr.strip()}")
    return result.stderr + result.stdout


def python_plan(root: Path, held: list[str]) -> Plan:
    manifest = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    exempt = manifest.get("tool", {}).get("uv", {}).get("exclude-newer-package") or {}
    locked = locked_versions((root / "uv.lock").read_text(encoding="utf-8"))
    plan = Plan()
    for name, version in sorted(locked.items()):
        if is_held(name, held) or name in exempt:
            continue
        bound = upper_bound(version)
        plan.arguments += ["--upgrade-package", f"{name}<{bound}" if bound else name]
    changes = parse_changes(_uv_lock(root, "--dry-run", *plan.arguments))
    for change in changes:
        (plan.violations if crosses(change.old, change.new) else plan.updates).append(change)
    moved = {change.name: change.new for change in changes}
    for change in parse_changes(_uv_lock(root, "--dry-run", "--upgrade")):
        if moved.get(change.name) == change.new:
            continue
        if is_held(change.name, held):
            reason = "monthly_hold"
        elif change.name in exempt:
            reason = "exempt from the cooldown"
        elif crosses(change.old, change.new):
            reason = "major"
        else:
            reason = "blocked by another package"
        plan.skipped.append(Skipped(change, reason))
    return plan


def apply_python(root: Path, plan: Plan) -> None:
    if plan.updates:
        _uv_lock(root, *plan.arguments)


# --- npm ----------------------------------------------------------------------


def npm_plan(root: Path, held: list[str]) -> Plan:
    """Direct dependencies with a newer version inside their range."""
    result = run(["pnpm", "outdated", "-r", "--compatible", "--json"], root)
    try:
        data = json.loads(result.stdout or "")
    except ValueError as exc:
        detail = (result.stderr or result.stdout).strip()[-500:]
        raise RuntimeError(f"pnpm outdated failed: {detail}") from exc
    # Exit code 1 only means that something is outdated.
    if not isinstance(data, dict) or "error" in data:
        raise RuntimeError(f"pnpm outdated failed: {data}")
    plan = Plan(arguments=[f"!{name}" for name in held])
    for key, row in sorted(data.items()):
        # A package locked at two versions is listed as name@version.
        name = key[: key.rindex("@")] if key.rfind("@") > 0 else key
        change = Change(name, str(row["current"]), str(row["latest"]))
        if change.old == change.new:
            continue  # pnpm also lists deprecated packages that have nothing newer
        if is_held(name, held):
            plan.skipped.append(Skipped(change, "monthly_hold"))
        else:
            plan.updates.append(change)
    return plan


def direct_versions(lock: str) -> dict[tuple[str, str], str]:
    """(importer, dependency) -> version of every direct dependency in pnpm-lock.yaml."""
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    # pnpm 12 puts its own version in a first document, ahead of the workspace's.
    documents = [d for d in yaml.load_all(lock, Loader=loader) if d]
    return {
        (importer, name): str(item["version"]).partition("(")[0]
        for data in documents
        for importer, groups in (data.get("importers") or {}).items()
        for group in ("dependencies", "devDependencies", "optionalDependencies")
        for name, item in (groups.get(group) or {}).items()
    }


def npm_violations(before: str, after: str, held: list[str]) -> list[str]:
    old, new = direct_versions(before), direct_versions(after)
    problems = []
    for key, version in sorted(old.items()):
        importer, name = key
        moved = new.get(key)
        if moved == version:
            continue
        try:
            major = moved is not None and crosses(version, moved)
        except InvalidVersion:  # link:, file: and other non-version references
            major = True
        if moved is None or major or is_held(name, held):
            problems.append(f"{importer}: {name} {version} -> {moved}")
    return problems


def apply_npm(root: Path, plan: Plan, held: list[str]) -> None:
    lock = root / "pnpm-lock.yaml"
    original = lock.read_bytes()
    members = [root / i / "package.json" for i in _importers(original)]
    manifests = {path: path.read_bytes() for path in members}
    command = ["pnpm", "update", "-r", "--no-save", "--lockfile-only", *plan.arguments]
    try:
        result = run(command, root)
        if result.returncode != 0:
            raise RuntimeError(f"pnpm update failed:\n{(result.stderr or result.stdout).strip()}")
        problems = npm_violations(original.decode(), lock.read_text(encoding="utf-8"), held)
        problems += [f"{p}: changed" for p, data in manifests.items() if p.read_bytes() != data]
        if problems:
            raise RuntimeError("the update went too far:\n  " + "\n  ".join(problems))
    except (RuntimeError, OSError):
        lock.write_bytes(original)
        for path, data in manifests.items():
            if path.read_bytes() != data:
                path.write_bytes(data)
        raise


def _importers(lock: bytes) -> list[str]:
    return sorted({importer for importer, _ in direct_versions(lock.decode("utf-8"))})


# --- Command ------------------------------------------------------------------


def show(plan: Plan) -> None:
    for title, items in (("Updates", plan.updates), ("Not updated", plan.skipped)):
        print(f"{title} ({len(items)}):")
        for item in items:
            print(f"  {item}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("ecosystem", choices=("python", "npm"))
    parser.add_argument("--dry-run", action="store_true", help="list the updates, write nothing")
    args = parser.parse_args(argv)
    try:
        held = held_names("pypi" if args.ecosystem == "python" else "npm")
        plan = (python_plan if args.ecosystem == "python" else npm_plan)(REPO_ROOT, held)
        show(plan)
        if plan.violations:
            listed = "\n  ".join(map(str, plan.violations))
            raise RuntimeError(f"a major version would be taken (nothing written):\n  {listed}")
        if args.dry_run:
            return 0
        if args.ecosystem == "python":
            apply_python(REPO_ROOT, plan)
        else:
            apply_npm(REPO_ROOT, plan, held)
    except (OSError, ValueError, KeyError, RuntimeError, yaml.YAMLError) as exc:
        print(f"update_locks: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
