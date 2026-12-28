"""Report end-of-life dates, known vulnerabilities and pending updates of the dependencies.

Reads ``registry/versions.yaml``, the declared language and tool versions (see
``check_versions.py``) and every tracked ``uv.lock`` / ``pnpm-lock.yaml``, and asks:

- endoflife.date: Node, Python, Terraform, pnpm and the AWS Lambda runtimes
- ``uv audit`` / ``pnpm audit``: advisories for the locked versions
- ``uv lock --dry-run`` / ``pnpm outdated``: what ``update_locks.py`` would move

No credentials are needed and nothing is written but the report. ``needs_issue=true`` when:

- a version is inside the upgrade window (``policy``), unless an exception covers it
- an advisory is not listed in ``advisories``
- an exception or a listed advisory is past its ``review_by``
- the monthly batch has something to update
- a source could not be read (a gap must not look like "no problems")

The issue is public, so the report has only package names, versions and advisory IDs, never
whether this repository is exploitable. Run with ``just deps-refresh-report``; the monthly
run is .github/workflows/dependency-refresh.yml. See maintenance/docs/dependency-policy.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import yaml

import repo_git
from check import check_versions as cv
from check import update_locks
from check.check_model_refs import read_text

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "registry" / "versions.yaml"
DOC_URL = "maintenance/docs/dependency-policy.md"
EOL_API = "https://endoflife.date/api/v1/products/{}/"
PRODUCTS = {"node": "nodejs", "python": "python", "terraform": "terraform", "pnpm": "pnpm"}
LAMBDA = "aws-lambda"
SERIES_COMPONENTS = {"node": 1, "python": 2, "terraform": 2, "pnpm": 1}

Releases = dict[str, dict]


@dataclass(frozen=True)
class Advisory:
    lock: str
    package: str
    version: str
    id: str
    aliases: frozenset[str]
    fixed_in: str
    severity: str = ""

    @property
    def ids(self) -> frozenset[str]:
        return self.aliases | {self.id}


@dataclass
class Section:
    title: str
    reasons: list[str] = field(default_factory=list)  # each one needs an issue
    notes: list[str] = field(default_factory=list)  # report only


# --- End of life --------------------------------------------------------------


def fetch_releases(product: str) -> Releases:
    request = urllib.request.Request(EOL_API.format(product), headers={"User-Agent": "curl/8"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    releases = {str(r["name"]): r for r in data["result"]["releases"]}  # newest first
    if not releases:
        raise ValueError(f"{product}: no releases")
    return releases


def months_before(day: dt.date, months: int) -> dt.date:
    index = day.year * 12 + day.month - 1 - months
    year, month = divmod(index, 12)
    last = (dt.date(year + (month == 11), (month + 1) % 12 + 1, 1) - dt.timedelta(days=1)).day
    return dt.date(year, month + 1, min(day.day, last))


def _day(value: object) -> dt.date | None:
    return dt.date.fromisoformat(value) if isinstance(value, str) else None


def deadline(item: cv.Declaration, releases: dict[str, Releases]) -> tuple[dt.date | None, str]:
    """(earliest end date, note) of a declared version; the cloud runtime's date counts too."""
    size = SERIES_COMPONENTS[item.tool]
    series = cv.show((item.version or ())[:size])
    language = releases[PRODUCTS[item.tool]].get(series)
    dates = []
    if language is not None and (end := _day(language.get("eolFrom"))):
        dates.append((end, "end of life"))
    if item.path.endswith(".tf"):  # nodejs24.x, python3.14: a Lambda runtime name
        runtime = releases[LAMBDA].get(item.raw)
        if runtime is None:
            raise ValueError(f"{item.where}: {item.raw} is not in {LAMBDA}")
        # eoasFrom is the deprecation date, eolFrom the day updates are blocked.
        if end := _day(runtime.get("eoasFrom")):
            dates.append((end, "Lambda deprecation"))
    return min(dates) if dates else (None, "")


def eol_section(
    declarations: Iterable[cv.Declaration],
    config: cv.Config,
    policy: dict,
    releases: dict[str, Releases],
    today: dt.date,
) -> Section:
    section = Section("End of life")
    groups: dict[tuple[str, str, bool], list[cv.Declaration]] = defaultdict(list)
    for item in declarations:
        if item.tool not in PRODUCTS or item.version is None:
            continue
        size = SERIES_COMPONENTS[item.tool]
        if len(item.version) < size:
            continue  # "3" floats to the newest 3.x
        if item.floor and cv.show(item.version[:size]) not in releases[PRODUCTS[item.tool]]:
            continue
        excepted = any(cv.covers(entry, item) for entry in config.exceptions)
        key = item.raw if item.path.endswith(".tf") else cv.show(item.version[:size])
        groups[item.tool, key + (" (lower bound)" if item.floor else ""), excepted].append(item)
    for (tool, name, excepted), items in sorted(groups.items()):
        item = items[0]
        series = cv.show((item.version or ())[: SERIES_COMPONENTS[tool]])
        known = releases[PRODUCTS[tool]]
        if series not in known:
            section.reasons.append(f"{tool} {name}: unknown to endoflife.date ({item.where})")
            continue
        end, what = deadline(item, releases)
        ended = bool(known[series].get("isEol")) or (end is not None and end <= today)
        # A lower bound is raised only once its series has ended.
        due = ended or (
            not item.floor
            and end is not None
            and today >= months_before(end, policy["upgrade_before_eol_months"])
        )
        text = f"{tool} {name}: " + (f"{what} {end}" if end else "no end date announced")
        if tool == "terraform" and not item.floor:
            behind = list(known).index(series)
            text += f", {behind} series behind {next(iter(known))}"
            due = due or behind >= policy["terraform_max_series_behind"]
        if due:
            paths = sorted({i.path for i in items})
            more = f" and {len(paths) - 3} more" if len(paths) > 3 else ""
            text += f" — {', '.join(f'`{p}`' for p in paths[:3])}{more}"
        if due and not excepted:
            section.reasons.append(text)
        else:
            section.notes.append(text + (" (exception)" if excepted else ""))
    return section


# --- Vulnerabilities ----------------------------------------------------------


def parse_uv_audit(lock: str, data: dict) -> list[Advisory]:
    return [
        Advisory(
            lock=lock,
            package=row["dependency"]["name"],
            version=row["dependency"]["version"],
            id=row["id"],
            aliases=frozenset(row.get("aliases") or []),
            fixed_in=", ".join(row.get("fix_versions") or []),
        )
        for row in data["vulnerabilities"]
    ]


def parse_pnpm_audit(lock: str, data: dict) -> list[Advisory]:
    return [
        Advisory(
            lock=lock,
            package=row["module_name"],
            version=", ".join(sorted({f["version"] for f in row["findings"]})),
            id=row["github_advisory_id"],
            aliases=frozenset(row.get("cves") or []),
            fixed_in=row.get("patched_versions") or "",
            severity=row.get("severity") or "",
        )
        for row in data["advisories"].values()
    ]


def audit(root: Path, lock: str) -> list[Advisory]:
    """Known advisories for one lock file. Both tools exit 1 when they find any."""
    path = PurePosixPath(lock)
    python = path.name == "uv.lock"
    if python:
        command = ["uv", "audit", "--frozen", "--output-format", "json"]
    else:
        command = ["pnpm", "audit", "--json"]
        if path.parent != PurePosixPath("."):
            command.append("--ignore-workspace")  # a lock of its own below the workspace root
    result = update_locks.run(command, root / path.parent)
    try:
        data = json.loads(result.stdout)
        return (parse_uv_audit if python else parse_pnpm_audit)(lock, data)
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        lines = (result.stderr or result.stdout).strip().splitlines() or [repr(exc)]
        raise RuntimeError(f"{' '.join(command[:2])}: {lines[-1][:300]}") from exc


def dedupe(advisories: Iterable[Advisory]) -> list[Advisory]:
    """One entry per package and vulnerability; databases name the same one differently."""
    kept: list[Advisory] = []
    for item in advisories:
        if not any(
            (o.lock, o.package, o.version) == (item.lock, item.package, item.version)
            and o.ids & item.ids
            for o in kept
        ):
            kept.append(item)
    return kept


def vulnerability_section(
    lock: str, advisories: list[Advisory], accepted: Iterable[cv.AcceptedAdvisory]
) -> Section:
    section = Section(f"Known vulnerabilities: `{lock}`")
    known = {entry.id for entry in accepted}
    groups: dict[tuple[bool, str, str], list[Advisory]] = defaultdict(list)
    for item in dedupe(advisories):
        groups[bool(item.ids & known), item.package, item.version].append(item)
    for (listed, package, version), items in sorted(groups.items()):
        parts = []
        for item in sorted(items, key=lambda i: i.id):
            details = [item.severity, f"fixed in {item.fixed_in}" if item.fixed_in else "no fix"]
            parts.append(f"{item.id} ({', '.join(d for d in details if d)})")
        text = f"`{package}` {version}: {'; '.join(parts)}"
        (section.notes if listed else section.reasons).append(
            text + (" (listed in `advisories`)" if listed else "")
        )
    return section


# --- Updates and reviews ------------------------------------------------------


def update_section(ecosystem: str, plan: update_locks.Plan) -> Section:
    section = Section(f"Monthly batch: {ecosystem} (`just locks-update {ecosystem}`)")
    section.reasons = [str(change) for change in plan.updates]
    section.reasons += [f"{change} (crosses its bound)" for change in plan.violations]
    section.notes = [f"not updated: {item}" for item in plan.skipped]
    return section


def review_section(config: cv.Config, found: set[str] | None, today: dt.date) -> Section:
    """``found``: every advisory ID seen, or None when an audit failed."""
    section = Section("Reviews of registry/versions.yaml")
    for entry in config.exceptions:
        text = f"exception {entry.tool} {cv.show(entry.version)}: review by {entry.review_by}"
        (section.reasons if today > entry.review_by else section.notes).append(text)
    for item in config.advisories:
        text = f"advisory {item.id}: review by {item.review_by}"
        if found is not None and item.id not in found:
            text += ", no longer reported (remove it)"
        (section.reasons if today > item.review_by else section.notes).append(text)
    return section


# --- Report -------------------------------------------------------------------


def lock_files(paths: Iterable[str]) -> list[str]:
    return sorted(
        path
        for path in paths
        if PurePosixPath(path).name in ("uv.lock", "pnpm-lock.yaml")
        and not any(
            PurePosixPath(path).full_match(glob)
            for glob in ("plans/**", "*/plans/**", "templates/**")
        )
    )


def build(root: Path, config_path: Path, today: dt.date) -> tuple[list[Section], list[str]]:
    """Every section, and what could not be checked."""
    config = cv.load_config(config_path)
    policy = yaml.safe_load(config_path.read_text(encoding="utf-8"))["policy"]
    tracked = repo_git.tracked_files(root)
    declarations, problems = cv.collect(tracked, read_text(root))
    locks = lock_files(tracked)
    missing = sorted(repo_git.missing_submodules(root))
    problems += [f"{name}: submodule is not checked out" for name in missing]

    def attempt[T](label: str, call: Callable[[], T]) -> Callable[[], T | None]:
        def guarded() -> T | None:
            try:
                return call()
            except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
                problems.append(f"{label}: {str(exc).strip() or type(exc).__name__}")
                return None

        return guarded

    def plan(ecosystem: str) -> update_locks.Plan:
        if ecosystem == "npm":
            return update_locks.npm_plan(root, update_locks.held_names("npm", config_path))
        return update_locks.python_plan(root, update_locks.held_names("pypi", config_path))

    products = (*PRODUCTS.values(), LAMBDA)
    with ThreadPoolExecutor(max_workers=6) as pool:
        eol = {
            p: pool.submit(attempt(f"endoflife.date {p}", lambda p=p: fetch_releases(p)))
            for p in products
        }
        audits = {
            lock: pool.submit(attempt(lock, lambda lock=lock: audit(root, lock))) for lock in locks
        }
        plans = {
            name: pool.submit(attempt(f"{name} updates", lambda name=name: plan(name)))
            for name in ("python", "npm")
        }
    releases = {p: r for p, future in eol.items() if (r := future.result()) is not None}
    # Without its data, a tool is left out here and named in `problems`.
    readable = [
        d
        for d in declarations
        if PRODUCTS.get(d.tool) in releases and (LAMBDA in releases or not d.path.endswith(".tf"))
    ]
    sections = []
    ends = attempt("end of life", lambda: eol_section(readable, config, policy, releases, today))()
    if ends is not None:
        sections.append(ends)
    found: set[str] | None = set()
    for lock, future in audits.items():
        advisories = future.result()
        if advisories is None:
            found = None
            continue
        if found is not None:
            found.update(*(item.ids for item in advisories))
        sections.append(vulnerability_section(lock, advisories, config.advisories))
    for name, future in plans.items():
        if (result := future.result()) is not None:
            sections.append(update_section(name, result))
    sections.append(review_section(config, found, today))
    return sections, sorted(problems)


def needs_issue(sections: list[Section], problems: list[str]) -> bool:
    return bool(problems) or any(section.reasons for section in sections)


def render(sections: list[Section], problems: list[str], today: dt.date) -> str:
    out = [f"# Dependency refresh report ({today})", ""]
    counts = [f"- {s.title}: {len(s.reasons)}" for s in sections if s.reasons]
    if problems:
        counts.insert(0, f"- **Not checked: {len(problems)}** (see below)")
    if counts:
        out += ["Needs attention:", "", *counts, "", f"Follow the monthly steps in `{DOC_URL}`."]
    else:
        out.append("Nothing to do.")
    if problems:
        out += ["", "## Not checked", ""]
        out += ["These could not be read, so problems there would not show up in this report.", ""]
        out += [f"- {' '.join(p.split())}" for p in problems]
    for section in sections:
        out += ["", f"## {section.title}", ""]
        out += [f"- {line}" for line in section.reasons] or ["Nothing to do."]
        if section.notes:
            out += ["", "<details><summary>For information</summary>", ""]
            out += [f"- {line}" for line in section.notes]
            out += ["", "</details>"]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, help="write the Markdown here (default: stdout)")
    parser.add_argument(
        "--github-output", type=Path, help="append needs_issue=true|false to this file"
    )
    parser.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    args = parser.parse_args(argv)
    try:
        sections, problems = build(REPO_ROOT, args.config, args.today)
    except (OSError, ValueError, KeyError, RuntimeError, yaml.YAMLError) as exc:
        print(f"dependency_refresh_report: {exc}", file=sys.stderr)
        return 1
    text = render(sections, problems, args.today)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text)
    result = needs_issue(sections, problems)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"needs_issue={'true' if result else 'false'}\n")
    print(f"needs_issue={result} ({len(problems)} not checked)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
