"""Check declared language and tool versions against the version policy SSOT.

Reads ``registry/versions.yaml`` and the version declarations in the tracked files
(``git ls-files``) of the umbrella and every checked-out submodule, and reports:

- error: a version that ``banned`` rules out, or a lower bound (``engines``,
  ``requires-python``) that still allows one
- warning: a version that differs from the source of truth (mise.toml for Node and
  Terraform, .python-version, the root packageManager for pnpm, the root
  ``[tool.uv] required-version`` for uv)
- warning: a version that cannot be read (``latest``, an unresolved expression) or a
  file that cannot be parsed
- warning: an exception past its ``review_by``, or one that matches nothing; an entry of
  ``advisories`` past its ``review_by``

``exceptions`` silence the first two. A lower bound is only compared with ``banned``:
``>=22`` allows Node 26 as well, so it is not a mismatch.

Only fixed file formats are read (see ``READERS``); versions in prose are not.
Terraform's ``required_version`` is left out because it does not choose a version.
End-of-life dates are not looked up here, since that needs network access.
``--warn-only`` always exits 0 (to list what a new ``banned`` entry would hit).
Run with ``just versions-check``. See maintenance/docs/dependency-policy.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import tomllib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import yaml

import repo_git
from check.check_model_refs import read_text

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "registry" / "versions.yaml"
SSOT_REL = "registry/versions.yaml"
POLICY_KEYS = ("upgrade_before_eol_months", "cooldown_days", "terraform_max_series_behind")
TOOLS = ("node", "pnpm", "python", "terraform", "uv")
# How many leading components have to agree with the source of truth (pnpm: all given).
ALIGNED_COMPONENTS = {"node": 1, "python": 2, "terraform": 2, "pnpm": 3}

# Never read: upstream mirrors, vendored packages, compiled agentic workflows, plans,
# templates (except the kits below), test data, and the ai-logs VM that is about to be retired.
EXCLUDED = (
    "**/output/**",
    "**/node_modules/**",
    "**/*.lock.yml",
    "**/tests/**",
    "plans/**",
    "*/plans/**",
    "templates/**",
    "infra/ai-logs/docker/**",
    "infra/ai-logs/terraform/*.tf",
)
# Read even though EXCLUDED covers them (a glob cannot say "except"): a kit hands its versions
# to new repositories, so they must not fall behind the ones used here.
INCLUDED = ("templates/core/kit-*/**",)

Version = tuple[int, ...]


@dataclass(frozen=True)
class Declaration:
    path: str
    line: int
    tool: str
    raw: str
    version: Version | None  # None: cannot be read as a version
    floor: bool = False  # a lower bound rather than the version in use

    @property
    def where(self) -> str:
        return f"{self.path}:{self.line}"


@dataclass(frozen=True)
class Banned:
    tool: str
    up_to: Version
    reason: str


@dataclass(frozen=True)
class ExceptionEntry:
    tool: str
    version: Version
    paths: tuple[str, ...]
    review_by: dt.date


@dataclass(frozen=True)
class AcceptedAdvisory:
    id: str
    review_by: dt.date


@dataclass(frozen=True)
class Config:
    banned: tuple[Banned, ...]
    exceptions: tuple[ExceptionEntry, ...]
    advisories: tuple[AcceptedAdvisory, ...] = ()


@dataclass(frozen=True)
class Truth:
    versions: dict[str, Version]
    uv_range: str


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def parse_version(text: str) -> Version | None:
    match = re.match(r"v?(\d+(?:\.\d+)*)", text.strip())
    return tuple(int(part) for part in match.group(1).split(".")) if match else None


def show(version: Version) -> str:
    return ".".join(map(str, version))


# --- registry/versions.yaml ---------------------------------------------------


def _mapping(value: object, where: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected a mapping")
    return value


def _strings(value: object, where: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not value or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{where}: expected a non-empty list of strings")
    return tuple(value)


def _tool_version(item: dict, key: str, where: str) -> tuple[str, Version]:
    if item.get("tool") not in TOOLS:
        raise ValueError(f"{where}: tool must be one of {', '.join(TOOLS)}")
    value = item.get(key)
    if not isinstance(value, str) or not re.fullmatch(r"\d+(\.\d+)*", value):
        raise ValueError(f'{where}: {key} must be a quoted version such as "3.10"')
    if not item.get("reason"):
        raise ValueError(f"{where}: reason is required")
    return item["tool"], parse_version(value) or ()


def _review_by(item: dict, where: str) -> dt.date:
    review_by = item.get("review_by")
    if type(review_by) is not dt.date:
        raise ValueError(f"{where}: review_by must be a date (YYYY-MM-DD)")
    return review_by


def load_config(path: Path = CONFIG_PATH) -> Config:
    data = _mapping(yaml.safe_load(path.read_text(encoding="utf-8")), str(path))
    policy = _mapping(data.get("policy"), "policy")
    for key in POLICY_KEYS:
        if type(policy.get(key)) is not int or policy[key] < 0:
            raise ValueError(f"policy.{key}: expected a non-negative integer")
    banned = []
    for index, raw in enumerate(data.get("banned") or []):
        item = _mapping(raw, f"banned[{index}]")
        tool, up_to = _tool_version(item, "up_to", f"banned[{index}]")
        banned.append(Banned(tool, up_to, str(item["reason"]).strip()))
    exceptions = []
    for index, raw in enumerate(data.get("exceptions") or []):
        where = f"exceptions[{index}]"
        item = _mapping(raw, where)
        tool, version = _tool_version(item, "version", where)
        paths = _strings(item.get("paths"), f"{where}.paths")
        exceptions.append(ExceptionEntry(tool, version, paths, _review_by(item, where)))
    advisories = []
    for index, raw in enumerate(data.get("advisories") or []):
        where = f"advisories[{index}]"
        item = _mapping(raw, where)
        if not isinstance(item.get("id"), str) or not item.get("reason"):
            raise ValueError(f"{where}: id and reason are required")
        advisories.append(AcceptedAdvisory(item["id"], _review_by(item, where)))
    for ecosystem, entries in _mapping(data.get("monthly_hold") or {}, "monthly_hold").items():
        if ecosystem not in ("npm", "pypi"):
            raise ValueError(f"monthly_hold.{ecosystem}: expected npm or pypi")
        for index, raw in enumerate(entries or []):
            where = f"monthly_hold.{ecosystem}[{index}]"
            item = _mapping(raw, where)
            _strings(item.get("names"), f"{where}.names")
            _strings(item.get("used_by"), f"{where}.used_by")
            if not item.get("reason"):
                raise ValueError(f"{where}: reason is required")
    return Config(tuple(banned), tuple(exceptions), tuple(advisories))


# --- Reading declarations -----------------------------------------------------


def _line_of(text: str, *needles: str) -> int:
    """First line that contains every needle (1 when none does)."""
    for number, line in enumerate(text.splitlines(), start=1):
        if all(needle in line for needle in needles):
            return number
    return 1


def _increment(version: Version) -> Version:
    return (*version[:-1], version[-1] + 1)


def npm_floor(spec: str) -> Version:
    """Lowest version an npm range allows ((0,) when it has no lower bound)."""
    floors = []
    for alternative in spec.split("||"):
        alternative = re.sub(r"(\S+)\s+-\s+(\S+)", r">=\1 <=\2", alternative)
        lows: list[Version] = [(0,)]
        for operator, number in re.findall(r"(>=|<=|[<>^~=]?)\s*v?(\d+(?:\.\d+)*)", alternative):
            if operator in ("<", "<="):
                continue
            version = tuple(map(int, number.split(".")))
            lows.append(_increment(version) if operator == ">" else version)
        floors.append(max(lows))
    return min(floors)


def python_floor(spec: str) -> Version:
    """Lowest version a PEP 440 specifier allows ((0,) when it has no lower bound)."""
    lows: list[Version] = [(0,)]
    for part in spec.split(","):
        match = re.match(r"\s*(>=|~=|===?|>)\s*(\d+(?:\.\d+)*)", part)
        if match:
            lows.append(tuple(map(int, match.group(2).split("."))))
    return max(lows)


def read_mise(path: str, text: str) -> Iterator[Declaration]:
    for key, value in (tomllib.loads(text).get("tools") or {}).items():
        tool = {"nodejs": "node"}.get(key, key)
        if tool not in TOOLS:
            continue
        for item in value if isinstance(value, list) else [value]:
            raw = str(item.get("version", "") if isinstance(item, dict) else item)
            yield Declaration(path, _line_of(text, key, raw), tool, raw, parse_version(raw))


def read_python_version(path: str, text: str) -> Iterator[Declaration]:
    for number, line in enumerate(text.splitlines(), start=1):
        if line.strip() and not line.startswith("#"):
            yield Declaration(path, number, "python", line.strip(), parse_version(line))


def read_package_json(path: str, text: str) -> Iterator[Declaration]:
    data = json.loads(text)
    manager = data.get("packageManager") or ""
    if manager.startswith("pnpm@"):
        raw = manager.removeprefix("pnpm@")
        line = _line_of(text, '"packageManager"')
        yield Declaration(path, line, "pnpm", raw, parse_version(raw))
    for tool in ("node", "pnpm"):
        spec = (data.get("engines") or {}).get(tool)
        if spec:
            line = _line_of(text, f'"{tool}"', spec)
            yield Declaration(path, line, tool, spec, npm_floor(spec), floor=True)


def read_pyproject(path: str, text: str) -> Iterator[Declaration]:
    spec = (tomllib.loads(text).get("project") or {}).get("requires-python")
    if spec:
        line = _line_of(text, "requires-python")
        yield Declaration(path, line, "python", spec, python_floor(spec), floor=True)


# The inline script metadata block, as defined by PEP 723.
_SCRIPT_BLOCK_RE = re.compile(r"(?m)^# /// script\s*$\n(?P<body>(?:^#(?: .*)?$\n)+?)^# ///\s*$")


def read_script(path: str, text: str) -> Iterator[Declaration]:
    match = _SCRIPT_BLOCK_RE.search(text)
    if match is None:
        return
    body = "".join(line[2:] + "\n" for line in match.group("body").splitlines())
    spec = tomllib.loads(body).get("requires-python")
    if spec:
        line = _line_of(text, "# requires-python")
        yield Declaration(path, line, "python", spec, python_floor(spec), floor=True)


_IMAGES = {
    "node": "node",
    "python": "python",
    "hashicorp/terraform": "terraform",
    "astral-sh/uv": "uv",
    "astral/uv": "uv",
}


def _image(path: str, line: int, image: str) -> Iterator[Declaration]:
    name, _, tag = image.removeprefix("docker://").partition("@")[0].partition(":")
    name = re.sub(r"^(?:docker\.io/|ghcr\.io/)?(?:library/)?", "", name)
    tool = _IMAGES.get(name)
    if tool is None:
        return
    yield Declaration(path, line, tool, image, parse_version(tag))
    if tool == "uv" and (python := re.search(r"python(\d+(?:\.\d+)*)", tag)):
        yield Declaration(path, line, "python", image, parse_version(python.group(1)))


# Versions in the RUN lines this repository uses to install tools.
_RUN_PATTERNS = (
    ("node", re.compile(r"nodesource\.com/setup_([\w.]+)")),
    ("pnpm", re.compile(r"\bpnpm@([^\s\"']+)")),
    ("uv", re.compile(r"astral\.sh/uv/(?:([\w.]+)/)?install\.sh")),
)


def read_dockerfile(path: str, text: str) -> Iterator[Declaration]:
    args: dict[str, str] = {}
    stages: set[str] = set()

    def expand(value: str) -> str:
        return re.sub(
            r"\$\{?(\w+)(?::-([^}]*))?\}?",
            lambda m: args.get(m.group(1)) or m.group(2) or m.group(0),
            value,
        )

    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        if match := re.match(r"\s*ARG\s+(\w+)=(\S*)", line, re.I):
            args[match.group(1)] = match.group(2).strip("\"'")
            continue
        if match := re.match(r"\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", line, re.I):
            if match.group(1) not in stages:
                yield from _image(path, number, expand(match.group(1)))
            if match.group(2):
                stages.add(match.group(2))
            continue
        if match := re.match(r"\s*COPY\s.*?--from=(\S+)", line, re.I):
            if match.group(1) not in stages:
                yield from _image(path, number, expand(match.group(1)))
            continue
        for tool, pattern in _RUN_PATTERNS:
            for match in pattern.finditer(expand(line)):
                raw = match.group(1) or "latest"
                yield Declaration(path, number, tool, raw, parse_version(raw))


def read_static_web_app(path: str, text: str) -> Iterator[Declaration]:
    runtime = str((json.loads(text).get("platform") or {}).get("apiRuntime") or "")
    tool, _, raw = runtime.partition(":")
    if tool in ("node", "python"):
        line = _line_of(text, '"apiRuntime"')
        yield Declaration(path, line, tool, runtime, parse_version(raw))


_TF_RUNTIME_RE = re.compile(r'^\s*runtime\s*=\s*"((nodejs|python)([\d.]*)[^"]*)"')


def read_terraform(path: str, text: str) -> Iterator[Declaration]:
    for number, line in enumerate(text.splitlines(), start=1):
        if match := _TF_RUNTIME_RE.match(line):
            tool = "node" if match.group(2) == "nodejs" else "python"
            yield Declaration(path, number, tool, match.group(1), parse_version(match.group(3)))


LINES = "__lines__"


class _LineLoader(yaml.SafeLoader):
    """Safe loader that adds a ``LINES`` entry (key -> line of its value) to every mapping."""


def _construct_mapping(loader: _LineLoader, node: yaml.MappingNode) -> dict:
    loader.flatten_mapping(node)
    data = {}
    lines = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=True)
        data[key] = loader.construct_object(value_node, deep=True)
        lines[key] = value_node.start_mark.line + 1
    data[LINES] = lines
    return data


_LineLoader.add_constructor("tag:yaml.org,2002:map", _construct_mapping)

_SETUP_ACTIONS = {
    "actions/setup-node": ("node", "node-version"),
    "actions/setup-python": ("python", "python-version"),
    "astral-sh/setup-uv": ("uv", "version"),
    "hashicorp/setup-terraform": ("terraform", "terraform_version"),
    "pnpm/action-setup": ("pnpm", "version"),
}
_EXPRESSION_RE = re.compile(r"\$\{\{\s*(env|matrix)\.([\w-]+)\s*\}\}")


def read_workflow(path: str, text: str) -> Iterator[Declaration]:
    data = yaml.load(text, Loader=_LineLoader)
    for name, job in (data.get("jobs") or {}).items():
        if name == LINES:
            continue
        strategy = job.get("strategy") or {}
        matrix = strategy.get("matrix") if isinstance(strategy, dict) else None
        containers = [job.get("container"), *(job.get("services") or {}).values()]
        for container in containers:
            image = container.get("image") if isinstance(container, dict) else container
            if isinstance(image, str):
                yield from _image(path, _line_of(text, image), image)
        for step in job.get("steps") or []:
            uses = str(step.get("uses") or "")
            if uses.startswith("docker://"):
                yield from _image(path, step[LINES]["uses"], uses)
            tool, key = _SETUP_ACTIONS.get(uses.partition("@")[0], ("", ""))
            inputs = step.get("with") or {}
            # Without the input the action reads the version from the repository's manifest.
            if not tool or inputs.get(key) is None:
                continue
            value = inputs[key]
            line = inputs[LINES][key]
            if match := _EXPRESSION_RE.fullmatch(str(value).strip()):
                scopes = (
                    (step.get("env"), job.get("env"), data.get("env"))
                    if match.group(1) == "env"
                    else (matrix,)
                )
                for scope in scopes:
                    if isinstance(scope, dict) and match.group(2) in scope:
                        value = scope[match.group(2)]
                        line = scope[LINES][match.group(2)]
                        break
            for item in value if isinstance(value, list) else [value]:
                yield Declaration(path, line, tool, str(item), parse_version(str(item)))


Reader = Callable[[str, str], Iterator[Declaration]]
READERS: tuple[tuple[str, Reader], ...] = (
    ("**/mise.toml", read_mise),
    ("**/.mise.toml", read_mise),
    ("**/.python-version", read_python_version),
    ("**/package.json", read_package_json),
    ("**/pyproject.toml", read_pyproject),
    ("**/*.py", read_script),
    ("**/Dockerfile", read_dockerfile),
    ("**/Dockerfile.*", read_dockerfile),
    ("**/*.Dockerfile", read_dockerfile),
    ("**/staticwebapp.config.json", read_static_web_app),
    ("**/*.tf", read_terraform),
    ("**/.github/workflows/*.yml", read_workflow),
    ("**/.github/workflows/*.yaml", read_workflow),
)


def is_excluded(path: PurePosixPath) -> bool:
    if any(path.full_match(glob) for glob in INCLUDED):
        return False
    return any(path.full_match(glob) for glob in EXCLUDED)


def collect(
    paths: Iterable[str], read: Callable[[str], str | None]
) -> tuple[list[Declaration], list[str]]:
    """Every declaration in the files, and a warning for each file that cannot be parsed."""
    declarations: list[Declaration] = []
    problems: list[str] = []
    for path in sorted(set(paths)):
        pure = PurePosixPath(path)
        if is_excluded(pure):
            continue
        reader = next((r for glob, r in READERS if pure.full_match(glob)), None)
        text = read(path) if reader else None
        if reader is None or text is None:
            continue
        try:
            declarations.extend(reader(path, text))
        except (ValueError, TypeError, AttributeError, yaml.YAMLError) as exc:
            summary = str(exc).splitlines()[0] if str(exc) else type(exc).__name__
            problems.append(f"{path}: cannot be read ({summary})")
    return declarations, problems


# --- Comparing ----------------------------------------------------------------


def load_truth(read: Callable[[str], str | None]) -> Truth:
    versions: dict[str, Version] = {}
    sources: tuple[tuple[str, Reader, tuple[str, ...]], ...] = (
        ("mise.toml", read_mise, ("node", "terraform")),
        (".python-version", read_python_version, ("python",)),
        ("package.json", read_package_json, ("pnpm",)),
    )
    for path, reader, tools in sources:
        for item in reader(path, read(path) or ("{}" if path.endswith(".json") else "")):
            if item.tool in tools and item.version and not item.floor:
                versions.setdefault(item.tool, item.version)
        missing = [tool for tool in tools if tool not in versions]
        if missing:
            raise ValueError(f"{path}: no version of {', '.join(missing)} (source of truth)")
    root = tomllib.loads(read("pyproject.toml") or "")
    uv_range = root.get("tool", {}).get("uv", {}).get("required-version")
    if not uv_range:
        raise ValueError("pyproject.toml: no [tool.uv] required-version (source of truth)")
    return Truth(versions, uv_range)


def in_range(version: Version, spec: str) -> bool:
    """Whether some release of ``version`` (``0.13`` means any 0.13.x) is in the range."""
    for part in spec.split(","):
        match = re.fullmatch(r"\s*(>=|<=|==|<|>)\s*(\d+(?:\.\d+)*)\s*", part)
        if match is None:
            raise ValueError(f"required-version {spec}: unsupported specifier {part.strip()!r}")
        operator, bound = match.group(1), tuple(map(int, match.group(2).split(".")))
        same_series = len(version) < len(bound) and bound[: len(version)] == version
        size = max(len(version), len(bound))
        left = version + (0,) * (size - len(version))
        right = bound + (0,) * (size - len(bound))
        ok = {
            ">=": left >= right or same_series,
            ">": left > right or same_series,
            "<=": left <= right,
            "<": left < right,
            "==": left == right or same_series,
        }[operator]
        if not ok:
            return False
    return True


def banned_entry(config: Config, item: Declaration) -> Banned | None:
    if item.version is None:
        return None
    for entry in config.banned:
        size = len(entry.up_to)
        if entry.tool != item.tool:
            continue
        if item.floor:
            hit = (item.version + (0,) * size)[:size] <= entry.up_to
        elif len(item.version) < size:  # "3" floats to the newest 3.x
            hit = item.version < entry.up_to[: len(item.version)]
        else:
            hit = item.version[:size] <= entry.up_to
        if hit:
            return entry
    return None


def mismatch(truth: Truth, item: Declaration) -> str | None:
    """The expected version when the declaration differs from the source of truth."""
    if item.floor or item.version is None:
        return None
    if item.tool == "uv":
        return None if in_range(item.version, truth.uv_range) else truth.uv_range
    expected = truth.versions[item.tool]
    size = min(ALIGNED_COMPONENTS[item.tool], len(item.version), len(expected))
    if item.version[:size] == expected[:size]:
        return None
    return show(expected[: ALIGNED_COMPONENTS[item.tool]])


def covers(entry: ExceptionEntry, item: Declaration) -> bool:
    return (
        entry.tool == item.tool
        and item.version is not None
        and item.version[: len(entry.version)] == entry.version
        and any(PurePosixPath(item.path).full_match(glob) for glob in entry.paths)
    )


def check(
    config: Config, truth: Truth, declarations: Iterable[Declaration], today: dt.date
) -> Report:
    report = Report()
    used: set[tuple[int, str]] = set()
    for item in declarations:
        covering = [i for i, entry in enumerate(config.exceptions) if covers(entry, item)]
        for index in covering:
            used.update(
                (index, glob)
                for glob in config.exceptions[index].paths
                if PurePosixPath(item.path).full_match(glob)
            )
        if covering:
            continue
        if item.version is None:
            report.warnings.append(f"{item.where}: {item.tool} {item.raw!r} names no version")
        elif entry := banned_entry(config, item):
            verb = "allows" if item.floor else "is"
            report.errors.append(
                f"{item.where}: {item.tool} {item.raw} {verb} a banned version "
                f"({show(entry.up_to)} and older): {entry.reason}"
            )
        elif expected := mismatch(truth, item):
            report.warnings.append(f"{item.where}: {item.tool} {item.raw}, expected {expected}")
    for index, entry in enumerate(config.exceptions):
        name = f"{SSOT_REL}: exception {entry.tool} {show(entry.version)}"
        if today > entry.review_by:
            report.warnings.append(f"{name} was due for review by {entry.review_by}")
        report.warnings.extend(
            f"{name}: {glob} matches no such declaration (remove it)"
            for glob in entry.paths
            if (index, glob) not in used
        )
    report.warnings.extend(
        f"{SSOT_REL}: advisory {item.id} was due for review by {item.review_by}"
        for item in config.advisories
        if today > item.review_by
    )
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--warn-only", action="store_true", help="always exit 0")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        read = read_text(REPO_ROOT)
        truth = load_truth(read)
        declarations, problems = collect(repo_git.tracked_files(REPO_ROOT), read)
        report = check(config, truth, declarations, dt.date.today())
    except (OSError, ValueError, yaml.YAMLError, RuntimeError) as exc:
        print(f"check_versions: {exc}", file=sys.stderr)
        return 1
    warnings = problems + report.warnings
    if warnings:
        print(f"Version warnings ({len(warnings)}):", file=sys.stderr)
        for line in warnings:
            print(f"  {line}", file=sys.stderr)
    if report.errors:
        label = "warnings" if args.warn_only else "errors"
        print(f"Banned versions ({len(report.errors)} {label}):", file=sys.stderr)
        for line in report.errors:
            print(f"  {line}", file=sys.stderr)
    print(f"Checked {len(declarations)} version declarations.")
    return 1 if report.errors and not args.warn_only else 0


if __name__ == "__main__":
    sys.exit(main())
