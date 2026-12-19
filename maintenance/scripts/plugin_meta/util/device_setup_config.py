"""Shared loader for registry/device-setup.yaml, the SSOT for what a device must set up.

``parse`` validates the shape strictly (unknown keys and check kinds are errors)
and reports every problem at once. Format: maintenance/docs/device-setup.md.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
CONFIG_PATH = REPO_ROOT / "registry" / "device-setup.yaml"

KINDS = ("infra", "tools", "hooks", "env", "local_configs")
LEVELS = ("required", "optional")
SCOPES = ("device", "checkout")
PROFILES = ("owner",)
OS_NAMES = ("windows", "macos", "linux")
ENV_NAME_RE = re.compile(r"[A-Z][A-Z0-9_]*")

_ID_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_VERSION_RE = re.compile(r"\d+(\.\d+)*")
_IPV4_RE = re.compile(r"(?<![\d.])\d{1,3}(?:\.\d{1,3}){3}(?![\d.])")
_REQUIRED_KEYS = ("id", "title", "why", "level", "scope", "checks", "fix", "doc")
_OPTIONAL_KEYS = ("profile", "when", "by_user", "covers")


class DeviceSetupError(ValueError):
    """One line per problem."""


@dataclass(frozen=True)
class Item:
    id: str
    title: str
    why: str
    level: str
    scope: str
    checks: list[dict[str, Any]]
    fix: str
    doc: str
    profile: str | None = None
    when: dict[str, Any] = field(default_factory=dict)
    by_user: bool = False
    covers: dict[str, list[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class NoSetup:
    kind: str
    names: list[str]
    reason: str


@dataclass(frozen=True)
class DeviceSetup:
    items: list[Item]
    no_setup: list[NoSetup]


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\n" not in value


def _is_text_list(value: Any) -> bool:
    return isinstance(value, list) and bool(value) and all(_is_text(v) for v in value)


def _has_keys(value: Any, required: set[str], optional: set[str] = frozenset()) -> bool:
    return isinstance(value, dict) and required <= set(value) <= required | optional


def is_allowed_path(value: Any) -> bool:
    """``~/...`` or a repo-relative posix path that stays inside its root."""
    if not _is_text(value) or "\\" in value or ":" in value or value.startswith("/"):
        return False
    if value.startswith("~") and not value.startswith("~/"):
        return False
    return ".." not in PurePosixPath(value).parts


def _expectation_error(value: Any) -> str | None:
    if _has_keys(value, {"equals"}) and _is_text(value["equals"]):
        return None
    if _has_keys(value, {"url"}) and _has_keys(value["url"], {"scheme", "port"}, {"path"}):
        url = value["url"]
        path = url.get("path", "/")
        if _is_text(url["scheme"]) and type(url["port"]) is int and str(path).startswith("/"):
            return None
    return "expected value must be {equals: text} or {url: {scheme, port, path?}}"


def _expect_errors(value: Any) -> list[str]:
    if not isinstance(value, dict) or not value:
        return ["expect must be a non-empty mapping"]
    return [f"{key}: {error}" for key, v in value.items() if (error := _expectation_error(v))]


def _file_error(value: Any) -> list[str]:
    return [] if is_allowed_path(value) else [f"path must be repo-relative or ~/...: {value!r}"]


def _command_errors(value: Any) -> list[str]:
    if not _has_keys(value, {"name"}, {"min_version"}):
        return ["needs name, and optionally min_version"]
    errors = []
    name = value["name"]
    if isinstance(name, dict):
        if not set(name) <= {*OS_NAMES, "default"} or "default" not in name:
            errors.append(f"name mapping takes default and {'/'.join(OS_NAMES)}")
        elif not all(_is_text(v) for v in name.values()):
            errors.append("name mapping values must be text")
    elif not _is_text(name):
        errors.append("name must be text or a mapping by OS")
    version = value.get("min_version")
    if version is not None and not (isinstance(version, str) and _VERSION_RE.fullmatch(version)):
        errors.append('min_version must be a quoted version such as "3.11"')
    return errors


def _recent_errors(value: Any) -> list[str]:
    if not _has_keys(value, {"file", "keys", "mode", "within_days"}):
        return ["needs file, keys, mode and within_days"]
    errors = _file_error(value["file"])
    if not _is_text_list(value["keys"]):
        errors.append("keys must be a list of text")
    if value["mode"] not in ("any", "all"):
        errors.append("mode must be any or all")
    if type(value["within_days"]) is not int or value["within_days"] < 1:
        errors.append("within_days must be a positive integer")
    return errors


def check_errors(check: Any, *, nested: bool = False) -> list[str]:
    """Problems of one entry of ``checks`` (a mapping with exactly one kind)."""
    if not isinstance(check, dict) or len(check) != 1:
        return [f"a check is a mapping with exactly one kind: {check!r}"]
    kind, value = next(iter(check.items()))
    errors: list[str]
    if kind in ("any_of", "all_of"):
        if not isinstance(value, list) or len(value) < 2:
            errors = ["needs at least two checks"]
        elif kind == "all_of" and not nested:
            errors = ["only inside any_of (checks are already combined with and)"]
        else:
            errors = [e for child in value for e in check_errors(child, nested=True)]
    elif kind == "env":
        ok = isinstance(value, str) and ENV_NAME_RE.fullmatch(value)
        errors = [] if ok else ["must be a variable name"]
    elif kind == "file":
        errors = _file_error(value)
    elif kind == "config_key":
        if _has_keys(value, {"file", "keys"}):
            errors = _file_error(value["file"])
            if not _is_text_list(value["keys"]):
                errors.append("keys must be a list of text")
        else:
            errors = ["needs file and keys"]
    elif kind == "config_match":
        if _has_keys(value, {"file", "expect"}):
            errors = _file_error(value["file"]) + _expect_errors(value["expect"])
        else:
            errors = ["needs file and expect"]
    elif kind == "command":
        errors = _command_errors(value)
    elif kind == "recent":
        errors = _recent_errors(value)
    elif kind == "claude_env":
        if _has_keys(value, {"present", "expect"}) and _is_text_list(value["present"]):
            errors = _expect_errors(value["expect"])
        else:
            errors = ["needs present (list) and expect"]
    elif kind == "codex_trust":
        errors = [] if value is True else ["must be true"]
    elif kind == "manual":
        errors = [] if _is_text(value) else ["must be one line of text"]
    else:
        return [f"unknown check kind {kind!r}"]
    return [f"{kind}: {error}" for error in errors]


def _when_errors(when: Any, level: Any) -> list[str]:
    if not isinstance(when, dict) or not when or not set(when) <= {"os", "any", "note"}:
        return ["when takes os, any and note"]
    errors = []
    if "os" in when and not (_is_text_list(when["os"]) and set(when["os"]) <= set(OS_NAMES)):
        errors.append(f"when.os must be a list of {'/'.join(OS_NAMES)}")
    if "any" in when:
        conditions = when["any"]
        if not isinstance(conditions, list) or not conditions:
            errors.append("when.any must be a non-empty list")
        else:
            for condition in conditions:
                ok = (
                    _has_keys(condition, {"command"})
                    or _has_keys(condition, {"skill"})
                    or _has_keys(condition, {"hook"}, {"agent"})
                ) and all(_is_text(v) for v in condition.values())
                if not ok:
                    errors.append(
                        f"when.any takes command, skill or hook (with agent): {condition!r}"
                    )
    if "note" in when:
        if not _is_text(when["note"]):
            errors.append("when.note must be one line of text")
        if level != "optional":
            errors.append("when.note cannot be evaluated, so only optional items may use it")
    return errors


def _item_errors(raw: dict[str, Any]) -> list[str]:
    errors = [f"missing {key}" for key in _REQUIRED_KEYS if key not in raw]
    errors += [f"unknown key {k!r}" for k in raw if k not in (*_REQUIRED_KEYS, *_OPTIONAL_KEYS)]
    if errors:
        return errors
    if not _is_text(raw["id"]) or not _ID_RE.fullmatch(raw["id"]):
        errors.append("id must be kebab-case")
    errors += [
        f"{k} must be one line of text" for k in ("title", "why", "fix") if not _is_text(raw[k])
    ]
    if raw["level"] not in LEVELS:
        errors.append(f"level must be one of {', '.join(LEVELS)}")
    if raw["scope"] not in SCOPES:
        errors.append(f"scope must be one of {', '.join(SCOPES)}")
    if "profile" in raw and raw["profile"] not in PROFILES:
        errors.append(f"profile must be one of {', '.join(PROFILES)}")
    if "by_user" in raw and not isinstance(raw["by_user"], bool):
        errors.append("by_user must be true or false")
    doc = raw["doc"]
    if not is_allowed_path(doc) or doc.startswith("~"):
        errors.append("doc must be a repo-relative path")
    if not isinstance(raw["checks"], list) or not raw["checks"]:
        errors.append("checks must be a non-empty list")
    else:
        errors += [e for check in raw["checks"] for e in check_errors(check)]
    if "when" in raw:
        errors += _when_errors(raw["when"], raw["level"])
    covers = raw.get("covers", {})
    if not isinstance(covers, dict) or not set(covers) <= set(KINDS):
        errors.append(f"covers takes {', '.join(KINDS)}")
    else:
        errors += [
            f"covers.{k} must be a list of text" for k, v in covers.items() if not _is_text_list(v)
        ]
    return errors


def parse(data: Any) -> DeviceSetup:
    if not _has_keys(data, {"version", "items", "no_setup"}) or data["version"] != 1:
        raise DeviceSetupError("top level must have version: 1, items and no_setup")
    if not isinstance(data["items"], list) or not isinstance(data["no_setup"], list):
        raise DeviceSetupError("items and no_setup must be lists")
    errors: list[str] = []
    items: list[Item] = []
    seen: set[str] = set()
    for index, raw in enumerate(data["items"]):
        if not isinstance(raw, dict):
            errors.append(f"items[{index}]: must be a mapping")
            continue
        label = raw.get("id") if _is_text(raw.get("id")) else f"items[{index}]"
        problems = _item_errors(raw)
        if label in seen:
            problems.append("duplicate id")
        seen.add(label)
        if problems:
            errors += [f"{label}: {problem}" for problem in problems]
        else:
            items.append(Item(**raw))
    no_setup: list[NoSetup] = []
    for index, raw in enumerate(data["no_setup"]):
        ok = (
            _has_keys(raw, {"kind", "names", "reason"})
            and raw["kind"] in KINDS
            and _is_text_list(raw["names"])
            and _is_text(raw["reason"])
        )
        if ok:
            no_setup.append(NoSetup(**raw))
        else:
            errors.append(f"no_setup[{index}]: needs kind ({'/'.join(KINDS)}), names and reason")
    if errors:
        raise DeviceSetupError("\n".join(errors))
    return DeviceSetup(items, no_setup)


def load(path: Path = CONFIG_PATH) -> DeviceSetup:
    text = path.read_text(encoding="utf-8")
    # The repository is public; the infrastructure's addresses must not appear here.
    for number, line in enumerate(text.splitlines(), start=1):
        if _IPV4_RE.search(line) or "://" in line:
            raise DeviceSetupError(f"line {number}: no IP addresses or URLs in this file")
    return parse(yaml.safe_load(text))
