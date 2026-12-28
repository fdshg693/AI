from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import check_versions as cv  # noqa: E402
from check import dependency_refresh_report as drr  # noqa: E402
from check.update_locks import Change, Plan, Skipped  # noqa: E402

TODAY = dt.date(2026, 12, 22)
POLICY = {"upgrade_before_eol_months": 6, "terraform_max_series_behind": 2}
NO_CONFIG = cv.Config((), ())
RELEASES = {
    "nodejs": {
        "26": {"isEol": False, "eolFrom": "2029-04-30"},
        "24": {"isEol": False, "eolFrom": "2028-04-30"},
        "22": {"isEol": False, "eolFrom": "2027-04-30"},
        "20": {"isEol": True, "eolFrom": "2026-04-30"},
    },
    "python": {"3.14": {"isEol": False, "eolFrom": "2030-10-31"}},
    "terraform": {
        "1.18": {"isEol": False, "eolFrom": None},
        "1.17": {"isEol": False, "eolFrom": None},
        "1.16": {"isEol": False, "eolFrom": None},
    },
    "pnpm": {"12": {"isEol": False, "eolFrom": None}},
    "aws-lambda": {"python3.14": {"eoasFrom": "2029-06-30", "eolFrom": "2029-08-31"}},
}


def declare(tool: str, raw: str, path: str = "x", floor: bool = False) -> cv.Declaration:
    digits = raw.lstrip("abcdefghijklmnopqrstuvwxyz>=")
    return cv.Declaration(path, 1, tool, raw, cv.parse_version(digits), floor)


def eol(item: cv.Declaration, today: dt.date = TODAY, config: cv.Config = NO_CONFIG):
    return drr.eol_section([item], config, POLICY, RELEASES, today)


def test_months_before() -> None:
    assert drr.months_before(dt.date(2027, 4, 30), 6) == dt.date(2026, 10, 30)
    assert drr.months_before(dt.date(2027, 8, 31), 6) == dt.date(2027, 2, 28)
    assert drr.months_before(dt.date(2027, 6, 30), 6) == dt.date(2026, 12, 30)


def test_window_opens_six_months_before_the_end() -> None:
    assert eol(declare("node", "22.1")).reasons
    assert not eol(declare("node", "24")).reasons
    assert not eol(declare("node", "24"), dt.date(2027, 10, 29)).reasons
    assert eol(declare("node", "24"), dt.date(2027, 10, 30)).reasons


def test_lower_bound_counts_only_once_the_series_ended() -> None:
    assert not eol(declare("node", ">=22", floor=True)).reasons
    assert eol(declare("node", ">=20", floor=True)).reasons


def test_lambda_date_wins_when_it_is_earlier() -> None:
    item = declare("python", "python3.14", "infra/main.tf")
    assert not eol(item, dt.date(2028, 12, 29)).reasons
    assert "Lambda deprecation 2029-06-30" in eol(item, dt.date(2028, 12, 30)).reasons[0]


def test_terraform_counts_series_behind() -> None:
    assert not eol(declare("terraform", "1.17.3")).reasons
    assert "2 series behind 1.18" in eol(declare("terraform", "1.16.1")).reasons[0]


def test_exception_moves_the_line_to_the_notes() -> None:
    config = cv.Config((), (cv.ExceptionEntry("node", (22,), ("x",), TODAY),))
    section = eol(declare("node", "22"), config=config)
    assert section.reasons == []
    assert "(exception)" in section.notes[0]


def test_unknown_series_is_not_silent() -> None:
    assert "unknown to endoflife.date" in eol(declare("node", "99")).reasons[0]


def _uv_row(id_: str, *aliases: str) -> dict:
    return {
        "dependency": {"name": "pyjwt", "version": "2.13.0"},
        "id": id_,
        "aliases": list(aliases),
        "fix_versions": ["2.14.0"],
    }


def test_the_same_vulnerability_counts_once_and_can_be_listed() -> None:
    data = {"vulnerabilities": [_uv_row("GHSA-1", "CVE-1"), _uv_row("PYSEC-1", "CVE-1")]}
    advisories = drr.parse_uv_audit("uv.lock", data)
    section = drr.vulnerability_section("uv.lock", advisories, [])
    assert section.reasons == ["`pyjwt` 2.13.0: GHSA-1 (fixed in 2.14.0)"]
    listed = drr.vulnerability_section("uv.lock", advisories, [cv.AcceptedAdvisory("CVE-1", TODAY)])
    assert listed.reasons == []
    assert "listed in `advisories`" in listed.notes[0]


def test_pnpm_audit_row() -> None:
    row = {
        "module_name": "vite",
        "findings": [{"version": "5.4.21"}, {"version": "5.4.21"}],
        "github_advisory_id": "GHSA-2",
        "patched_versions": ">=6.4.2",
        "severity": "high",
    }
    advisories = drr.parse_pnpm_audit("pnpm-lock.yaml", {"advisories": {"1": row}})
    section = drr.vulnerability_section("pnpm-lock.yaml", advisories, [])
    assert section.reasons == ["`vite` 5.4.21: GHSA-2 (high, fixed in >=6.4.2)"]


@pytest.mark.parametrize("output", ["", '{"error": {"code": "offline"}}'])
def test_failed_audit_is_an_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, output: str
) -> None:
    monkeypatch.setattr(
        drr.update_locks, "run", lambda c, cwd: subprocess.CompletedProcess(c, 1, output, "down")
    )
    with pytest.raises(RuntimeError, match="down"):
        drr.audit(tmp_path, "pnpm-lock.yaml")


def test_review_section() -> None:
    config = cv.Config(
        (),
        (cv.ExceptionEntry("node", (22,), ("x",), TODAY - dt.timedelta(days=1)),),
        (cv.AcceptedAdvisory("GHSA-1", TODAY),),
    )
    section = drr.review_section(config, set(), TODAY)
    assert len(section.reasons) == 1
    assert "no longer reported" in section.notes[0]
    assert "no longer reported" not in drr.review_section(config, None, TODAY).notes[0]


def test_only_notes_raise_no_issue_but_a_gap_does() -> None:
    skipped = Skipped(Change("openai", "2.0", "3.0"), "major")
    section = drr.update_section("python", Plan(skipped=[skipped]))
    assert not drr.needs_issue([section], [])
    assert "Nothing to do." in drr.render([section], [], TODAY)
    assert drr.needs_issue([section], ["uv.lock: offline"])
    text = drr.render([section], ["uv.lock: offline"], TODAY)
    assert "Not checked: 1" in text and "- uv.lock: offline" in text


def test_build_keeps_the_rest_when_sources_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    config = tmp_path / "versions.yaml"
    config.write_text(
        "policy: {upgrade_before_eol_months: 6, cooldown_days: 7, terraform_max_series_behind: 2}\n"
    )
    (tmp_path / "mise.toml").write_text('[tools]\nnode = "22.1"\nterraform = "1.16.1"\n')
    files = ["mise.toml", "uv.lock", "pnpm-lock.yaml", "templates/uv.lock", "tools/plans/a/uv.lock"]
    monkeypatch.setattr(drr.repo_git, "tracked_files", lambda root: files)
    monkeypatch.setattr(drr.repo_git, "missing_submodules", lambda root: set())

    def releases(product: str) -> drr.Releases:
        if product == "terraform":
            raise OSError("timed out")
        return RELEASES[product]

    def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
        if command[:2] == ["pnpm", "audit"]:
            return subprocess.CompletedProcess(command, 0, json.dumps({"advisories": {}}), "")
        return subprocess.CompletedProcess(command, 2, "", "broken")

    monkeypatch.setattr(drr, "fetch_releases", releases)
    monkeypatch.setattr(drr.update_locks, "run", run)
    sections, problems = drr.build(tmp_path, config, TODAY)
    assert [p.partition(":")[0] for p in problems] == [
        "endoflife.date terraform",
        "npm updates",
        "python updates",
        "uv.lock",
    ]
    assert [s.title for s in sections] == [
        "End of life",
        "Known vulnerabilities: `pnpm-lock.yaml`",
        "Reviews of registry/versions.yaml",
    ]
    assert "node 22" in sections[0].reasons[0]
