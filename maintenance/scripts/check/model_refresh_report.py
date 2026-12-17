"""Report how the current OpenRouter Pareto front differs from the model SSOT.

Runs ``openrouter-models compare --json`` on the input and output price axes and
``openrouter-models list --json`` (the catalog, for existence), compares them with
``registry/models.yaml`` and writes a Markdown report. Three OpenRouter requests,
no API key.

Raises an issue (``needs_issue=true``) only for:

- a role whose cheapest input-price Pareto model meeting the floor is not adopted
  for that role (replacement candidate)
- an adopted model whose ``openrouter`` ID is gone from the catalog
- a newer Anthropic generation of an adopted family (the Claude Code alias may now
  resolve to it)
- ``reviewed_at`` older than ``review_interval_days``

Pareto membership changes, price / intelligence drift of adopted models, new
models on the front and overdue ``surfaces[].verified_at`` go into the report body
only (they are noisy, or need a login the workflow does not have).

The SSOT is never edited here: a person or agent re-evaluates it by hand
(maintenance/docs/model-selection.md). Run with ``just models-refresh-report``;
the monthly GitHub Actions run is .github/workflows/model-refresh.yml.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = REPO_ROOT / "registry" / "models.yaml"
DOC_URL = "maintenance/docs/model-selection.md"
# Relative changes below this are left out of the drift table (price rounding).
PRICE_TOLERANCE = 0.05
ANTHROPIC_RE = re.compile(r"^anthropic/claude-(opus|sonnet|haiku|fable)-([0-9]+(?:\.[0-9]+)*)$")


@dataclass(frozen=True)
class FrontModel:
    id: str
    name: str
    index: float
    price: float


@dataclass(frozen=True)
class Snapshot:
    prompt: tuple[FrontModel, ...]  # input-price Pareto, cheapest first
    completion: tuple[FrontModel, ...]  # output-price Pareto, cheapest first
    catalog: frozenset[str]  # every OpenRouter model ID


@dataclass
class Report:
    issue_reasons: list[str] = field(default_factory=list)
    sections: list[tuple[str, list[str]]] = field(default_factory=list)

    @property
    def needs_issue(self) -> bool:
        return bool(self.issue_reasons)


def _front(rows: object) -> tuple[FrontModel, ...]:
    if not isinstance(rows, list):
        raise ValueError("compare --json: expected a list")
    models = [
        FrontModel(
            str(r["id"]), str(r.get("name") or r["id"]), float(r["index"]), float(r["price"])
        )
        for r in rows
    ]
    return tuple(sorted(models, key=lambda m: m.price))


def _catalog(rows: object) -> frozenset[str]:
    if not isinstance(rows, list):
        raise ValueError("list --json: expected a list")
    return frozenset(str(r["id"]) for r in rows)


def _date(value: object) -> dt.date | None:
    if value is None:
        return None
    if isinstance(value, dt.date):
        return value
    return dt.date.fromisoformat(str(value))


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(p) for p in text.split("."))


def _money(value: float) -> str:
    return f"${value:g}"


def role_candidates(ssot: dict, snap: Snapshot) -> tuple[list[str], list[str]]:
    """Return (issue reasons, body lines) for the cheapest model per role."""
    reasons, lines = [], []
    models = ssot.get("models") or []
    for role, spec in (ssot.get("roles") or {}).items():
        floor = (spec or {}).get("min_intelligence")
        if floor is None:
            continue
        adopted = {
            m["openrouter"]
            for m in models
            if role in (m.get("roles") or []) and m.get("openrouter")
        }
        for axis, front in (("input", snap.prompt), ("output", snap.completion)):
            best = next((m for m in front if m.index >= floor), None)
            if best is None:
                lines.append(f"`{role}` ({axis}): no Pareto model meets the floor {floor}")
                continue
            status = "adopted" if best.id in adopted else "**not adopted**"
            lines.append(
                f"`{role}` (floor {floor}, {axis} price): `{best.id}` "
                f"index {best.index:g}, {_money(best.price)}/M — {status}"
            )
            if axis == "input" and best.id not in adopted:
                reasons.append(
                    f"Role `{role}`: the cheapest input-price Pareto model meeting the floor "
                    f"{floor} is `{best.id}` (index {best.index:g}, {_money(best.price)}/M); "
                    f"adopted: {', '.join(f'`{a}`' for a in sorted(adopted)) or 'none'}"
                )
    return reasons, lines


def missing_models(ssot: dict, snap: Snapshot) -> list[str]:
    return [
        f"`{m['name']}`: `{m['openrouter']}` is no longer in the OpenRouter catalog"
        for m in ssot.get("models") or []
        if m.get("openrouter") and m["openrouter"] not in snap.catalog
    ]


def newer_anthropic(ssot: dict, snap: Snapshot) -> list[str]:
    adopted: dict[str, tuple[int, ...]] = {}
    for m in ssot.get("models") or []:
        match = ANTHROPIC_RE.match(str(m.get("openrouter") or ""))
        if match:
            family, version = match.group(1), _version(match.group(2))
            adopted[family] = max(adopted.get(family, version), version)
    reasons = []
    for model_id in sorted(snap.catalog):
        match = ANTHROPIC_RE.match(model_id)
        if not match or match.group(1) not in adopted:
            continue
        if _version(match.group(2)) > adopted[match.group(1)]:
            reasons.append(
                f"`{model_id}` is newer than the adopted {match.group(1)} model: the Claude Code "
                f"alias `{match.group(1)}` may now resolve to it (confirm and update the SSOT)"
            )
    return reasons


def drift(ssot: dict, snap: Snapshot) -> list[str]:
    """Pareto membership and number changes of adopted models (body only)."""
    prompt = {m.id: m for m in snap.prompt}
    completion = {m.id: m for m in snap.completion}
    lines = []
    for m in ssot.get("models") or []:
        or_id = m.get("openrouter")
        evaluated = m.get("evaluated") or {}
        if not or_id or not evaluated:
            continue
        before = set(evaluated.get("pareto") or [])
        now = {
            axis for axis, front in (("input", prompt), ("output", completion)) if or_id in front
        }
        if before != now:
            lines.append(
                f"`{m['name']}`: Pareto axes {sorted(before) or 'none'} → {sorted(now) or 'none'}"
            )
        current = prompt.get(or_id) or completion.get(or_id)
        if (
            current
            and evaluated.get("intelligence") is not None
            and current.index != evaluated["intelligence"]
        ):
            lines.append(
                f"`{m['name']}`: intelligence {evaluated['intelligence']} → {current.index:g}"
            )
        for key, front in (("input", prompt), ("output", completion)):
            old, row = evaluated.get(key), front.get(or_id)
            if old and row and abs(row.price - old) / old > PRICE_TOLERANCE:
                lines.append(f"`{m['name']}`: {key} price {_money(old)} → {_money(row.price)}/M")
    return lines


def known_ids(ssot: dict) -> set[str]:
    ids: set[str] = set()
    for m in ssot.get("models") or []:
        ids.add(str(m.get("name")))
        if m.get("openrouter"):
            ids.add(str(m["openrouter"]))
        ids.update(str(s.get("id")) for s in m.get("surfaces") or [])
    return ids


def new_on_front(ssot: dict, snap: Snapshot) -> list[str]:
    known = known_ids(ssot)
    seen: dict[str, tuple[FrontModel, list[str]]] = {}
    for axis, front in (("input", snap.prompt), ("output", snap.completion)):
        for m in front:
            if m.id not in known:
                seen.setdefault(m.id, (m, []))[1].append(axis)
    return [
        f"`{m.id}` ({m.name}): index {m.index:g}, on the {'/'.join(axes)} front"
        for m, axes in seen.values()
    ]


def overdue(ssot: dict, today: dt.date) -> tuple[list[str], list[str]]:
    """Return (issue reasons for reviewed_at, body lines for verified_at)."""
    days = int(ssot.get("review_interval_days") or 31)
    limit = dt.timedelta(days=days)
    reasons, lines = [], []
    reviewed = _date(ssot.get("reviewed_at"))
    if reviewed is None or today - reviewed > limit:
        reasons.append(f"`reviewed_at` ({reviewed}) is older than {days} days")
    for m in ssot.get("models") or []:
        for s in m.get("surfaces") or []:
            at = _date(s.get("verified_at"))
            if at is not None and today - at > limit:
                lines.append(f"`{m['name']}` / {s.get('core')} `{s.get('id')}`: verified_at {at}")
    return reasons, lines


def build_report(ssot: dict, snap: Snapshot, today: dt.date) -> Report:
    report = Report()
    role_reasons, role_lines = role_candidates(ssot, snap)
    missing = missing_models(ssot, snap)
    anthropic = newer_anthropic(ssot, snap)
    review_reasons, surface_lines = overdue(ssot, today)
    report.issue_reasons = role_reasons + missing + anthropic + review_reasons
    report.sections = [
        ("Cheapest model per role", role_lines),
        ("Adopted models missing from OpenRouter", missing),
        ("Newer Anthropic generations", anthropic),
        ("Changes of adopted models (report only)", drift(ssot, snap)),
        ("New models on the Pareto front (report only)", new_on_front(ssot, snap)),
        ("Overdue surface verification (confirm by hand)", surface_lines),
    ]
    return report


def render(report: Report, ssot: dict, today: dt.date) -> str:
    out = [
        f"# Model refresh report ({today})",
        "",
        f"Compared `registry/models.yaml` (reviewed_at {ssot.get('reviewed_at')}) with "
        "`openrouter-models compare --json` (input and output price) and the OpenRouter catalog.",
        "",
        "## Needs a re-evaluation",
        "",
    ]
    if report.issue_reasons:
        out += [f"- {r}" for r in report.issue_reasons]
        out += ["", f"Follow the update steps in `{DOC_URL}` (定期更新)."]
    else:
        out.append("Nothing. The SSOT still matches the Pareto front.")
    for title, lines in report.sections:
        out += ["", f"## {title}", ""]
        out += [f"- {line}" for line in lines] if lines else ["None."]
    if any(title.startswith("Overdue surface") and lines for title, lines in report.sections):
        out += [
            "",
            "These IDs need a login or key, so this workflow cannot check them. See "
            f"`{DOC_URL}` (定期更新) for how to confirm them by hand.",
        ]
    return "\n".join(out) + "\n"


def run_cli(cli: list[str], args: list[str]) -> object:
    proc = subprocess.run([*cli, *args], capture_output=True, text=True, encoding="utf-8")
    if proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cli + args)} failed: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def fetch_snapshot(cli: list[str]) -> Snapshot:
    # --min-index 0: the role floors are applied here, not by compare.
    return Snapshot(
        prompt=_front(run_cli(cli, ["compare", "--json", "--min-index", "0"])),
        completion=_front(
            run_cli(cli, ["compare", "--json", "--min-index", "0", "--price", "completion"])
        ),
        catalog=_catalog(run_cli(cli, ["list", "--json", "--limit", "1000"])),
    )


def load_snapshot(prompt: Path, completion: Path, catalog: Path) -> Snapshot:
    def read(path: Path) -> object:
        return json.loads(path.read_text(encoding="utf-8"))

    return Snapshot(_front(read(prompt)), _front(read(completion)), _catalog(read(catalog)))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument(
        "--cli", default="openrouter-models", help="command that runs openrouter-models"
    )
    parser.add_argument(
        "--from-json",
        nargs=3,
        type=Path,
        metavar=("PROMPT", "COMPLETION", "CATALOG"),
        help="read saved compare (input / output price) and list JSON instead of fetching",
    )
    parser.add_argument("--output", type=Path, help="write the Markdown here (default: stdout)")
    parser.add_argument(
        "--github-output", type=Path, help="append needs_issue=true|false to this file"
    )
    parser.add_argument("--today", type=dt.date.fromisoformat, default=dt.date.today())
    args = parser.parse_args(argv)
    try:
        ssot = yaml.safe_load(args.config.read_text(encoding="utf-8")) or {}
        snap = (
            load_snapshot(*args.from_json)
            if args.from_json
            else fetch_snapshot(shlex.split(args.cli))
        )
    except (OSError, ValueError, KeyError, RuntimeError, yaml.YAMLError) as exc:
        print(f"model_refresh_report: {exc}", file=sys.stderr)
        return 1
    report = build_report(ssot, snap, args.today)
    text = render(report, ssot, args.today)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"needs_issue={'true' if report.needs_issue else 'false'}\n")
    print(
        f"needs_issue={report.needs_issue} ({len(report.issue_reasons)} reasons)", file=sys.stderr
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
