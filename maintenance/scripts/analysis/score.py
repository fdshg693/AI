"""Hotspot scores: change frequency x complexity (Adam Tornhill's hotspots).

- File: ``(revisions / max revisions) x (cognitive sum / max cognitive sum)``,
  both from 0 to 1, so the score is 0..1. The cognitive sum is over the file's
  functions in ``functions.json`` (lizard).
- Function: ``cognitive complexity x revisions of its file``.

Without usable history (:attr:`churn.Churn.available` is false) both fall back
to complexity alone: the file score is ``cognitive sum / max`` and the function
score is its cognitive complexity.

Findings from the collectors are not added to the score; they are listed as the
evidence of each hotspot. ``intentional-copy`` findings are left out of the
evidence (copies between skills are on purpose).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any

from analysis.collectors.lizard import FunctionMetrics
from analysis.findings import Finding

EVIDENCE_EXCLUDED = frozenset({"intentional-copy"})


@dataclass
class FileHotspot:
    path: str
    score: float
    revisions: int
    cognitive: int
    functions: int
    findings: list[Finding] = field(default_factory=list)

    def evidence(self) -> dict[str, int]:
        return dict(Counter(f.category for f in self.findings).most_common())

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "score": round(self.score, 4),
            "revisions": self.revisions,
            "cognitive": self.cognitive,
            "functions": self.functions,
            "evidence": self.evidence(),
            "findings": [f.to_dict() for f in self.findings],
        }


@dataclass
class FunctionHotspot:
    function: FunctionMetrics
    score: float
    revisions: int
    findings: list[Finding] = field(default_factory=list)

    @property
    def location(self) -> str:
        return f"{self.function.path}:{self.function.start}"

    def to_dict(self) -> dict[str, Any]:
        f = self.function
        return {
            "path": f.path,
            "line": f.start,
            "end": f.end,
            "name": f.name,
            "score": round(self.score, 4),
            "revisions": self.revisions,
            "cognitive": f.cognitive,
            "ccn": f.ccn,
            "nloc": f.nloc,
            "params": f.params,
            "findings": [finding.to_dict() for finding in self.findings],
        }


def evidence_by_path(findings: list[Finding]) -> dict[str, list[Finding]]:
    grouped: dict[str, list[Finding]] = defaultdict(list)
    for finding in findings:
        if finding.category not in EVIDENCE_EXCLUDED:
            grouped[finding.path].append(finding)
    for items in grouped.values():
        items.sort(key=lambda f: (f.line or 0, f.tool, f.rule))
    return grouped


def rank_files(
    functions: list[FunctionMetrics],
    revisions: Counter[str] | dict[str, int],
    findings: list[Finding],
    *,
    use_churn: bool = True,
) -> list[FileHotspot]:
    cognitive: Counter[str] = Counter()
    counts: Counter[str] = Counter()
    for function in functions:
        cognitive[function.path] += function.cognitive
        counts[function.path] += 1
    evidence = evidence_by_path(findings)
    max_cognitive = max(cognitive.values(), default=0) or 1
    max_revisions = max((revisions.get(p, 0) for p in cognitive), default=0) or 1
    ranked: list[FileHotspot] = []
    for path, total in cognitive.items():
        changed = revisions.get(path, 0)
        score = total / max_cognitive
        if use_churn:
            score *= changed / max_revisions
        ranked.append(
            FileHotspot(
                path=path,
                score=score,
                revisions=changed,
                cognitive=total,
                functions=counts[path],
                findings=evidence.get(path, []),
            )
        )
    ranked.sort(key=lambda h: (-h.score, -h.cognitive, h.path))
    return ranked


def rank_functions(
    functions: list[FunctionMetrics],
    revisions: Counter[str] | dict[str, int],
    findings: list[Finding],
    *,
    use_churn: bool = True,
) -> list[FunctionHotspot]:
    evidence = evidence_by_path(findings)
    ranked: list[FunctionHotspot] = []
    for function in functions:
        changed = revisions.get(function.path, 0)
        score = function.cognitive * (changed if use_churn else 1)
        inside = [
            f
            for f in evidence.get(function.path, [])
            if f.line is not None and function.start <= f.line <= function.end
        ]
        ranked.append(
            FunctionHotspot(function=function, score=score, revisions=changed, findings=inside)
        )
    ranked.sort(key=lambda h: (-h.score, -h.function.cognitive, h.function.path, h.function.start))
    return ranked
