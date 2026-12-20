"""Check model IDs in tracked files against the model selection SSOT.

Reads ``registry/models.yaml`` and the tracked files (``git ls-files``) of the
umbrella and every checked-out submodule, picks out model-ID-like strings by
provider pattern, and reports:

- error: an ID matching ``retired[].pattern`` (fnmatch on the whole ID, or on the
  part after ``author/`` for an OpenRouter ID; a ``:variant`` suffix is ignored)
- warning: an ID the SSOT does not list (``models[].name`` / ``openrouter`` /
  ``surfaces[].id``)
- warning: ``reviewed_at`` or a surface's ``verified_at`` older than
  ``review_interval_days``
- warning: an adopted model below its role's ``min_intelligence`` without an
  ``exception`` (or with no OpenRouter numbers at all)
- warning: an ``allow`` entry whose path glob matches no tracked file

Claude Code aliases (``haiku`` / ``sonnet`` ...) are bare words and are not picked
up. Paths listed in ``allow`` (tests, dated records) are skipped; mirrors of
upstream docs, lock files and compiled workflows are never scanned.

``--staged`` limits the scan to staged files and reports retired IDs only (for
pre-commit). ``--warn-only`` always exits 0 (to list what a new ``retired`` entry
would hit before replacing the references).
Run with ``just models-check``. See maintenance/docs/model-selection.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath

import yaml

import repo_git

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "registry" / "models.yaml"
SSOT_REL = "registry/models.yaml"
MAX_BYTES = 2_000_000
EXAMPLES_PER_ID = 3

# OpenRouter authors whose ``author/model`` IDs are picked up (tools/openrouter's
# DEFAULT_PROVIDERS). Other ``x/y`` strings are paths, not model IDs.
OPENROUTER_AUTHORS = (
    "openai",
    "anthropic",
    "google",
    "qwen",
    "z-ai",
    "minimax",
    "x-ai",
    "moonshotai",
    "deepseek",
)
_SEG = r"[a-z0-9]+(?:[.-][a-z0-9]+)*"
# Gemini families whose IDs have no digit. Listed by name because ``gemini-<word>``
# would also match ``gemini-cli`` and ``gemini-api``.
GEMINI_FAMILIES = ("helium",)
_GEMINI_FAMILY = rf"gemini-(?:{'|'.join(GEMINI_FAMILIES)})\b"
_PATTERNS = (
    # OpenRouter first so that ``openai/gpt-x`` is not also read as ``gpt-x``.
    # The model part must contain a digit (``openai/codex``, ``google/docs`` are paths)
    # or be a listed family, and not be an API version (``openai/v1``).
    rf"(?:{'|'.join(re.escape(a) for a in OPENROUTER_AUTHORS)})/"
    rf"(?=[a-z0-9.-]*[0-9]|{_GEMINI_FAMILY})(?!v[0-9]+\b)[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*(?::[a-z]+)?",
    rf"cline-pass/{_SEG}",
    r"claude-(?:opus|sonnet|haiku|fable)-[0-9]" + rf"(?:[.-]{_SEG})?",
    # Older generation-first naming: claude-<generation>-<family>[-<date>].
    r"claude-[0-9]" + rf"(?:[.-]{_SEG})?",
    r"gpt-[0-9]" + rf"(?:[.-]?{_SEG})?",
    r"o[0-9]-(?:mini|pro)",
    r"gemini-[0-9]" + rf"(?:[.-]{_SEG})?",
    _GEMINI_FAMILY + rf"(?:[.-]{_SEG})?",
    r"composer-[0-9]+(?:\.[0-9]+)*",
    r"grok-[0-9]" + rf"(?:[.-]{_SEG})?",
)
ID_RE = re.compile(r"(?<![\w./-])(?:" + "|".join(_PATTERNS) + r")(?![\w/])")

# Never scanned: mirrors of upstream docs, lock files, compiled agentic workflows
# (their .md source is scanned), vendored packages, and the SSOT itself.
EXCLUDED = (
    "**/output/**",
    "**/node_modules/**",
    "**/*.lock",
    "**/*.lock.yml",
    "**/*-lock.yaml",
    "**/*-lock.json",
    "**/package-lock.json",
    SSOT_REL,
)


@dataclass(frozen=True)
class Retired:
    pattern: str
    successor: str


@dataclass(frozen=True)
class Allow:
    path: str
    ids: tuple[str, ...]  # empty: every ID in the matching files


@dataclass(frozen=True)
class Config:
    known: frozenset[str]
    retired: tuple[Retired, ...]
    allow: tuple[Allow, ...]
    reviewed_at: dt.date
    review_interval_days: int
    surfaces_verified: tuple[tuple[str, str, dt.date], ...]  # (model, id, verified_at)
    floor_warnings: tuple[str, ...] = field(default=())


def _date(value: object, where: str) -> dt.date:
    if isinstance(value, dt.date):
        return value
    if isinstance(value, str):
        return dt.date.fromisoformat(value)
    raise ValueError(f"{where}: expected a date, got {value!r}")


def _floor_warnings(data: dict) -> list[str]:
    roles = data.get("roles") or {}
    warnings = []
    for model in data.get("models") or []:
        name = model.get("name")
        if model.get("exception"):
            continue
        evaluated = model.get("evaluated") or {}
        score = evaluated.get("intelligence")
        if score is None:
            warnings.append(f"{name}: no evaluated.intelligence and no exception")
            continue
        for role in model.get("roles") or []:
            floor = (roles.get(role) or {}).get("min_intelligence")
            if floor is None:
                warnings.append(f"{name}: unknown role {role}")
            elif score < floor:
                warnings.append(
                    f"{name}: intelligence {score} is below the {role} floor {floor} "
                    "(add an exception with the reason, or drop the role)"
                )
    return warnings


def load_config(path: Path = CONFIG_PATH) -> Config:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path}: top level must be a mapping")
    known: set[str] = set()
    verified: list[tuple[str, str, dt.date]] = []
    for model in data.get("models") or []:
        if not isinstance(model, dict) or not isinstance(model.get("name"), str):
            raise ValueError("models: each entry needs a string name")
        known.add(model["name"])
        if model.get("openrouter"):
            known.add(str(model["openrouter"]))
        for surface in model.get("surfaces") or []:
            if not isinstance(surface, dict) or not isinstance(surface.get("id"), str):
                raise ValueError(f"{model['name']}: each surface needs a string id")
            known.add(surface["id"])
            if surface.get("verified_at") is not None:
                at = _date(surface["verified_at"], f"{model['name']}/{surface['id']}")
                verified.append((model["name"], surface["id"], at))
    retired = []
    for item in data.get("retired") or []:
        if not isinstance(item, dict) or not isinstance(item.get("pattern"), str):
            raise ValueError("retired: each entry needs a string pattern")
        if not item.get("reason"):
            raise ValueError(f"retired {item['pattern']}: reason is required")
        retired.append(Retired(item["pattern"], str(item.get("successor") or "")))
    allow = []
    for item in data.get("allow") or []:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            raise ValueError("allow: each entry needs a string path")
        if not item.get("reason"):
            raise ValueError(f"allow {item['path']}: reason is required")
        ids = item.get("ids") or []
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise ValueError(f"allow {item['path']}: ids must be a list of strings")
        allow.append(Allow(item["path"], tuple(ids)))
    return Config(
        known=frozenset(known),
        retired=tuple(retired),
        allow=tuple(allow),
        reviewed_at=_date(data.get("reviewed_at"), "reviewed_at"),
        review_interval_days=int(data.get("review_interval_days") or 31),
        surfaces_verified=tuple(verified),
        floor_warnings=tuple(_floor_warnings(data)),
    )


def find_ids(text: str) -> Iterable[tuple[int, str]]:
    """Yield ``(line_number, id)`` for every model-ID-like string in ``text``."""
    for number, line in enumerate(text.splitlines(), start=1):
        for match in ID_RE.finditer(line):
            yield number, match.group(0).rstrip(".-")


def base_id(model_id: str) -> str:
    """Drop an OpenRouter variant suffix (``:free``, ``:nitro``)."""
    return model_id.split(":", 1)[0]


def retired_match(config: Config, model_id: str) -> Retired | None:
    base = base_id(model_id)
    candidates = {base, base.split("/", 1)[-1]}
    for item in config.retired:
        if any(fnmatchcase(c, item.pattern) for c in candidates):
            return item
    return None


def scanned(path: str) -> bool:
    pure = PurePosixPath(path)
    return not any(pure.full_match(glob) for glob in EXCLUDED)


def allowed(config: Config, path: str, model_id: str) -> bool:
    pure = PurePosixPath(path)
    return any(
        pure.full_match(entry.path) and (not entry.ids or model_id in entry.ids)
        for entry in config.allow
    )


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def check_files(
    config: Config,
    paths: Iterable[str],
    read: Callable[[str], str | None],
    *,
    retired_only: bool = False,
) -> Report:
    report = Report()
    unknown: dict[str, list[str]] = defaultdict(list)
    for path in sorted(set(paths)):
        if not scanned(path):
            continue
        text = read(path)
        if text is None:
            continue
        for number, model_id in find_ids(text):
            if allowed(config, path, model_id):
                continue
            hit = retired_match(config, model_id)
            if hit is not None:
                successor = f"; use {hit.successor}" if hit.successor else ""
                report.errors.append(f"{path}:{number}: {model_id} is retired{successor}")
            elif not retired_only and base_id(model_id) not in config.known:
                unknown[model_id].append(f"{path}:{number}")
    for model_id in sorted(unknown, key=lambda i: (-len(unknown[i]), i)):
        where = unknown[model_id]
        more = f", +{len(where) - EXAMPLES_PER_ID} more" if len(where) > EXAMPLES_PER_ID else ""
        report.warnings.append(
            f"{model_id}: not in {SSOT_REL} ({len(where)} refs: "
            f"{', '.join(where[:EXAMPLES_PER_ID])}{more})"
        )
    return report


def ssot_warnings(config: Config, today: dt.date, tracked: Iterable[str]) -> list[str]:
    limit = dt.timedelta(days=config.review_interval_days)
    warnings = []
    if today - config.reviewed_at > limit:
        warnings.append(
            f"{SSOT_REL}: reviewed_at {config.reviewed_at} is older than "
            f"{config.review_interval_days} days (re-evaluate the models)"
        )
    for name, surface_id, at in config.surfaces_verified:
        if today - at > limit:
            warnings.append(
                f"{SSOT_REL}: {name} surface {surface_id} verified_at {at} is older than "
                f"{config.review_interval_days} days (confirm it again)"
            )
    warnings.extend(f"{SSOT_REL}: {w}" for w in config.floor_warnings)
    tracked_paths = [PurePosixPath(p) for p in tracked]
    warnings.extend(
        f"{SSOT_REL}: allow {entry.path} matches no tracked file (remove it)"
        for entry in config.allow
        if not any(p.full_match(entry.path) for p in tracked_paths)
    )
    return warnings


def read_text(root: Path) -> Callable[[str], str | None]:
    def read(rel: str) -> str | None:
        path = root / rel
        try:
            if not path.is_file() or path.stat().st_size > MAX_BYTES:
                return None
            data = path.read_bytes()
        except OSError:
            return None
        if b"\0" in data[:8192]:
            return None
        return data.decode("utf-8", errors="replace")

    return read


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument(
        "--staged", action="store_true", help="scan staged files for retired IDs only"
    )
    parser.add_argument("--warn-only", action="store_true", help="always exit 0")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if args.staged:
            paths = repo_git.scoped_staged_files(REPO_ROOT)
            report = check_files(config, paths, read_text(REPO_ROOT), retired_only=True)
        else:
            tracked = repo_git.tracked_files(REPO_ROOT)
            report = check_files(config, tracked, read_text(REPO_ROOT))
            report.warnings[:0] = ssot_warnings(config, dt.date.today(), tracked)
    except (OSError, ValueError, yaml.YAMLError, RuntimeError) as exc:
        print(f"check_model_refs: {exc}", file=sys.stderr)
        return 1
    if report.warnings:
        print(f"Model reference warnings ({len(report.warnings)}):", file=sys.stderr)
        for line in report.warnings:
            print(f"  {line}", file=sys.stderr)
    if report.errors:
        label = "warnings" if args.warn_only else "errors"
        print(f"Retired model IDs ({len(report.errors)} {label}):", file=sys.stderr)
        for line in report.errors:
            print(f"  {line}", file=sys.stderr)
    return 1 if report.errors and not args.warn_only else 0


if __name__ == "__main__":
    sys.exit(main())
