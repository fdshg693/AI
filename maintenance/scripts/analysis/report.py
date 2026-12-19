"""Hotspot report: ``<out>/report.md`` (people and agents) and ``report.json``.

Reads what the collectors left in the output directory (``targets.json``,
``collectors/*.json``, ``functions.json``) and the churn from :mod:`analysis.churn`.

Layout of the Markdown:

1. Overview: targets, history, findings per collector and category, and what
   was not analysed (submodules not checked out, failed collectors, history).
2. Hotspots: top files and functions by score, each with ``path:line`` and the
   findings inside it as evidence.
3. Findings per category, files with the highest hotspot score first.
   ``intentional-copy`` comes last; findings whose message ends with
   "check before removing" (knip) are marked "要確認".
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from analysis.churn import Churn
from analysis.collectors.lizard import load_functions
from analysis.findings import CATEGORIES, CollectorResult, Finding, load_results
from analysis.score import FileHotspot, FunctionHotspot, rank_files, rank_functions

REPORT_MD = "report.md"
REPORT_JSON = "report.json"
CHECK_MARK = "check before removing"
# Category lists: findings shown per category in the Markdown (all are in the JSON).
DEFAULT_CATEGORY_LIMIT = 40


@dataclass
class Report:
    generated: str
    targets: dict[str, Any]
    churn: Churn
    results: list[CollectorResult]
    files: list[FileHotspot]
    functions: list[FunctionHotspot]

    @property
    def findings(self) -> list[Finding]:
        return [finding for result in self.results for finding in result.findings]

    def not_analysed(self) -> list[str]:
        notes = [
            f"`{repo}`: not checked out (no files, no history)"
            for repo in self.targets.get("skipped_repos", [])
        ]
        notes += [
            f"collector `{result.name}` failed: {result.error}"
            for result in self.results
            if result.error
        ]
        notes += [
            f"history of `{repo}` unavailable ({reason})"
            for repo, reason in self.churn.missing.items()
        ]
        if not self.churn.available:
            notes.append("no usable history: hotspots are ranked by complexity only")
        if not any(result.name == "lizard" and not result.error for result in self.results):
            notes.append("no lizard result (functions.json): hotspots cannot be scored")
        return notes


def build(out_dir: Path, churn: Churn, *, generated: str | None = None) -> Report:
    targets_path = out_dir / "targets.json"
    targets = json.loads(targets_path.read_text(encoding="utf-8")) if targets_path.is_file() else {}
    results = load_results(out_dir)
    findings = [finding for result in results for finding in result.findings]
    functions = load_functions(out_dir)
    use_churn = churn.available
    return Report(
        generated=generated or datetime.now().astimezone().isoformat(timespec="seconds"),
        targets=targets,
        churn=churn,
        results=results,
        files=rank_files(functions, churn.revisions, findings, use_churn=use_churn),
        functions=rank_functions(functions, churn.revisions, findings, use_churn=use_churn),
    )


# --- Markdown ------------------------------------------------------------------


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _evidence_label(findings: list[Finding], limit: int = 4) -> str:
    if not findings:
        return ""
    rules = Counter(f"{f.tool}:{f.rule}" for f in findings)
    shown = [f"{rule}×{n}" if n > 1 else rule for rule, n in rules.most_common(limit)]
    rest = len(rules) - len(shown)
    return ", ".join(shown) + (f", +{rest}" if rest > 0 else "")


def _finding_line(finding: Finding) -> str:
    where = f"{finding.path}:{finding.line}" if finding.line else finding.path
    symbol = f" `{finding.symbol}`" if finding.symbol else ""
    check = " **要確認**" if CHECK_MARK in finding.message else ""
    return f"- `{where}`{symbol} — {finding.tool}:{finding.rule} {_cell(finding.message)}{check}"


def _overview(report: Report) -> list[str]:
    t = report.targets
    c = report.churn.summary()
    lines = [
        "## 概要",
        "",
        f"- 生成: {report.generated}",
        f"- 対象: Python {t.get('python', '?')}・TS/JS {t.get('ts', '?')} ファイル"
        f"（除外 {t.get('excluded', '?')}）、リポジトリ {len(t.get('repos', []))}",
        f"- 履歴: {c['commits']} コミット（一括コミット {c['bulk_skipped']} 件を除外）、"
        f"変更のあったファイル {c['files_changed']}、最大変更回数 {c['max_revisions']}、"
        f"期間 {c['since'] or '全期間'}",
        f"- スコア: {'変更回数 × 認知的複雑度' if report.churn.available else '認知的複雑度のみ'}",
        "",
        "| collector | 件数 | 秒 | カテゴリ別 |",
        "| --- | ---: | ---: | --- |",
    ]
    for result in report.results:
        if result.error:
            lines.append(
                f"| {result.name} | 失敗 | {result.duration_s:.1f} | {_cell(result.error)} |"
            )
            continue
        counts = Counter(f.category for f in result.findings)
        detail = ", ".join(f"{cat} {n}" for cat, n in counts.most_common())
        lines.append(
            f"| {result.name} | {len(result.findings)} | {result.duration_s:.1f} | {detail} |"
        )
    notes = report.not_analysed()
    lines += ["", "### 解析しなかったもの", ""]
    lines += [f"- {note}" for note in notes] if notes else ["- なし"]
    return lines


def _hotspots(report: Report, top: int) -> list[str]:
    files = [h for h in report.files if h.score > 0][:top]
    lines = [
        "## ホットスポット（ファイル）",
        "",
        "| # | スコア | 変更 | 認知的複雑度 | 関数 | 根拠 | ファイル |",
        "| ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for i, h in enumerate(files, 1):
        evidence = ", ".join(f"{cat} {n}" for cat, n in h.evidence().items())
        lines.append(
            f"| {i} | {h.score:.3f} | {h.revisions} | {h.cognitive} | {h.functions} "
            f"| {evidence} | `{h.path}` |"
        )
    functions = [h for h in report.functions if h.score > 0][:top]
    lines += [
        "",
        "## ホットスポット（関数）",
        "",
        "| # | スコア | 認知的 | CCN | NLOC | 変更 | 関数 | 根拠 |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for i, h in enumerate(functions, 1):
        f = h.function
        lines.append(
            f"| {i} | {h.score:g} | {f.cognitive} | {f.ccn} | {f.nloc} | {h.revisions} "
            f"| `{h.location}` {_cell(f.name)} | {_cell(_evidence_label(h.findings))} |"
        )
    return lines


def _by_category(report: Report, categories: list[str] | None, limit: int) -> list[str]:
    rank = {h.path: i for i, h in enumerate(report.files)}
    order = [c for c in CATEGORIES if c != "intentional-copy"] + ["intentional-copy"]
    lines = ["## カテゴリ別"]
    for category in order:
        if categories and category not in categories:
            continue
        items = [f for f in report.findings if f.category == category]
        if not items:
            continue
        items.sort(key=lambda f: (rank.get(f.path, len(rank)), f.path, f.line or 0))
        lines += ["", f"### {category}（{len(items)}）", ""]
        if category == "intentional-copy":
            lines += ["スキル間の複製。ホットスポットの根拠には数えていない。", ""]
        shown = items if limit <= 0 else items[:limit]
        lines += [_finding_line(f) for f in shown]
        if len(items) > len(shown):
            lines.append(f"- …ほか {len(items) - len(shown)} 件（`{REPORT_JSON}` に全件）")
    return lines


def render_markdown(
    report: Report,
    *,
    top: int = 20,
    categories: list[str] | None = None,
    category_limit: int = DEFAULT_CATEGORY_LIMIT,
) -> str:
    lines = ["# 静的解析レポート（リファクタ候補）", ""]
    lines += _overview(report)
    lines += [""] + _hotspots(report, top)
    lines += [""] + _by_category(report, categories, category_limit)
    return "\n".join(lines) + "\n"


# --- JSON ----------------------------------------------------------------------


def to_json(report: Report, *, top: int = 20, categories: list[str] | None = None) -> dict:
    def cut(items: list) -> list:
        return items if top <= 0 else items[:top]

    findings = [f.to_dict() for f in report.findings if not categories or f.category in categories]
    return {
        "generated": report.generated,
        "scoring": "churn x cognitive" if report.churn.available else "cognitive only",
        "targets": report.targets,
        "history": report.churn.summary(),
        "collectors": [
            {
                "name": r.name,
                "error": r.error,
                "count": len(r.findings),
                "duration_s": round(r.duration_s, 3),
            }
            for r in report.results
        ],
        "not_analysed": report.not_analysed(),
        "files": [h.to_dict() for h in cut([h for h in report.files if h.score > 0])],
        "functions": [h.to_dict() for h in cut([h for h in report.functions if h.score > 0])],
        "findings": findings,
    }


def write(
    report: Report,
    out_dir: Path,
    *,
    top: int = 20,
    categories: list[str] | None = None,
    category_limit: int = DEFAULT_CATEGORY_LIMIT,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    md = out_dir / REPORT_MD
    md.write_text(
        render_markdown(report, top=top, categories=categories, category_limit=category_limit),
        encoding="utf-8",
    )
    js = out_dir / REPORT_JSON
    js.write_text(
        json.dumps(to_json(report, top=top, categories=categories), ensure_ascii=False, indent=2)
        + "\n",
        encoding="utf-8",
    )
    return md, js
