from __future__ import annotations

import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check import ci_budget  # noqa: E402
from check import ci_time_report as ctr  # noqa: E402

NOW = dt.datetime(2026, 12, 25, 12, tzinfo=dt.UTC)
TODAY = NOW.date()
WORKFLOW_DIR = ctr.REPO_ROOT / ".github" / "workflows"
PR_RUN = ctr.Key(ctr.MEMBER_WORKFLOW, "pull_request", ctr.RUN)
MEMBER_A = ctr.Key(ctr.MEMBER_WORKFLOW, "pull_request", ctr.MEMBER, "a")


def stamp(time: dt.datetime) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ")


class FakeGitHub:
    """Answers the three API calls of the report from the runs added to it."""

    def __init__(self) -> None:
        self.runs: list[dict] = []
        self.jobs: dict[int, list[dict]] = {}
        self.logs: dict[int, str] = {}
        self.calls: list[str] = []

    def add(
        self,
        days_ago: float,
        jobs: dict[str, int],
        log: str = "2026-12-25T10:00:00.0000000Z a: ok in 12s\n",
        workflow: str = ctr.MEMBER_WORKFLOW,
        event: str = "pull_request",
        rerun_after: int = 0,
    ) -> int:
        run_id = len(self.runs) + 1
        created = NOW - dt.timedelta(days=days_ago)
        started = created + dt.timedelta(seconds=rerun_after)
        self.runs.append(
            {
                "id": run_id,
                "created_at": stamp(created),
                "run_started_at": stamp(started),
                "workflow": workflow,
                "event": event,
            }
        )
        self.jobs[run_id] = []
        for index, (name, seconds) in enumerate(jobs.items()):
            job_id = run_id * 100 + index
            begin = started + dt.timedelta(seconds=5)
            self.jobs[run_id].append(
                {
                    "id": job_id,
                    "name": name,
                    "conclusion": "success",
                    "started_at": stamp(begin),
                    "completed_at": stamp(begin + dt.timedelta(seconds=seconds)),
                }
            )
            self.logs[job_id] = log
        return run_id

    def __call__(self, path: str) -> str:
        self.calls.append(path)
        if match := re.search(r"/workflows/([^/]+)/runs\?", path):
            query = {name: values[0] for name, values in parse_qs(urlsplit(path).query).items()}
            assert query["status"] == "success"
            since = query["created"].removeprefix(">=")
            rows = [
                run
                for run in self.runs
                if (run["workflow"], run["event"]) == (match[1], query["event"])
                and run["created_at"] >= since
            ]
            size, page = int(query["per_page"]), int(query["page"])
            chunk = rows[(page - 1) * size : page * size]
            return json.dumps({"total_count": len(rows), "workflow_runs": chunk})
        if match := re.search(r"/runs/(\d+)/jobs", path):
            return json.dumps({"jobs": self.jobs[int(match[1])]})
        if match := re.search(r"/jobs/(\d+)/logs$", path):
            return self.logs[int(match[1])]
        raise AssertionError(path)


@pytest.fixture
def github() -> FakeGitHub:
    return FakeGitHub()


@pytest.mark.parametrize(
    ("usage", "options"),
    [("--allow-escape-sequences  Allow", ["--allow-escape-sequences"]), ("--jq", [])],
)
def test_color_codes_are_allowed_when_gh_has_the_option(monkeypatch, usage, options):
    calls = []

    def run(command, **_):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, usage if "--help" in command else "log", "")

    monkeypatch.setattr(ctr.subprocess, "run", run)
    ctr.gh_api_options.cache_clear()
    try:
        assert ctr.gh_api("some/path") == "log"
    finally:
        ctr.gh_api_options.cache_clear()
    assert calls[-1] == ["gh", "api", *options, "some/path"]


def test_periods_and_events_are_apart(github):
    github.add(1, {"workspace-tests": 100})
    github.add(29, {"workspace-tests": 120})
    github.add(31, {"workspace-tests": 40})
    github.add(61, {"workspace-tests": 999})
    github.add(2, {"workspace-tests": 200}, event="push")
    measured, problems = ctr.collect(github, NOW)
    assert problems == []
    # The run starts 5 seconds before its jobs.
    assert sorted(measured[PR_RUN].current) == [105, 125]
    assert measured[PR_RUN].previous == [45]
    push = ctr.Key(ctr.MEMBER_WORKFLOW, "push", ctr.JOB, "workspace-tests")
    assert measured[push] == ctr.Times([200], [])
    assert measured[MEMBER_A] == ctr.Times([12, 12], [12])


def test_run_ends_with_its_last_job(github):
    github.add(1, {"check": 30, "workspace-tests": 100, "npminspect": 60})
    measured, _ = ctr.collect(github, NOW)
    assert measured[PR_RUN].current == [105]


def test_rerun_does_not_count_the_wait(github):
    github.add(1, {"workspace-tests": 100}, rerun_after=3600)
    measured, _ = ctr.collect(github, NOW)
    assert measured[PR_RUN].current == [105]


def test_partial_rerun_has_no_total(github):
    run = github.add(1, {"check": 30, "workspace-tests": 100}, rerun_after=3600)
    created = NOW - dt.timedelta(days=1)
    github.jobs[run][0]["started_at"] = stamp(created)
    github.jobs[run][0]["completed_at"] = stamp(created + dt.timedelta(seconds=30))
    measured, problems = ctr.collect(github, NOW)
    assert PR_RUN not in measured
    assert measured[ctr.Key(ctr.MEMBER_WORKFLOW, "pull_request", ctr.JOB, "check")].current == [30]
    assert problems == []


def test_skipped_jobs_are_left_out(github):
    run = github.add(1, {"workspace-tests": 100, "deploy": 0})
    github.jobs[run][1].update(conclusion="skipped", started_at=None, completed_at=None)
    measured, problems = ctr.collect(github, NOW)
    assert problems == []
    assert {key.name for key in measured if key.kind == ctr.JOB} == {"workspace-tests"}


def test_logs_only_of_test_jobs_in_the_newest_runs(github):
    for hours in range(ctr.MEMBER_RUNS + 3):
        github.add(1 + hours / 24, {"workspace-tests": 100, "check": 30}, f"a: ok in {hours}s\n")
    github.add(1, {"workspace-tests": 100}, workflow="skill-site.yml")
    measured, _ = ctr.collect(github, NOW)
    assert sorted(measured[MEMBER_A].current) == list(range(ctr.MEMBER_RUNS))
    assert sum(path.endswith("/logs") for path in github.calls) == ctr.MEMBER_RUNS
    assert len(measured[PR_RUN].current) == ctr.MEMBER_RUNS + 3


def test_every_page_is_read(github, monkeypatch):
    monkeypatch.setattr(ctr, "PER_PAGE", 2)
    for _ in range(5):
        github.add(1, {"workspace-tests": 100})
    measured, problems = ctr.collect(github, NOW)
    assert problems == []
    assert len(measured[PR_RUN].current) == 5


def test_runs_missing_from_the_answer_are_a_problem(github):
    github.add(1, {"workspace-tests": 100})

    def fetch(path: str) -> str:
        text = github(path)
        if "/workflows/skill-site.yml/" in path:
            return json.dumps({**json.loads(text), "total_count": 1200})
        return text

    _, problems = ctr.collect(fetch, NOW)
    assert len(problems) == len(ctr.EVENTS)
    assert "only 0 of 1200" in problems[0]


@pytest.mark.parametrize("part", ["/workflows/", "/runs/1/jobs", "/logs"])
def test_failed_calls_are_problems(github, part):
    github.add(1, {"workspace-tests": 100})

    def fetch(path: str) -> str:
        if part in path:
            raise RuntimeError("HTTP 403")
        return github(path)

    _, problems = ctr.collect(fetch, NOW)
    assert any("HTTP 403" in problem for problem in problems)


@pytest.mark.parametrize(("job", "log"), [("workspace-tests", "nothing\n"), ("renamed", "")])
def test_no_member_times_in_the_last_period_is_a_problem(github, job, log):
    github.add(1, {job: 100}, log)
    _, [problem] = ctr.collect(github, NOW)
    assert "no member times" in problem and "last 30 days" in problem


def test_earlier_runs_without_test_jobs_are_no_problem(github):
    github.add(1, {"workspace-tests": 100})
    github.add(40, {"check": 30})
    assert ctr.collect(github, NOW)[1] == []


def test_earlier_test_jobs_without_member_times_are_a_problem(github):
    github.add(1, {"workspace-tests": 100})
    github.add(40, {"workspace-tests": 100}, "nothing\n")
    _, [problem] = ctr.collect(github, NOW)
    assert "previous 30 days" in problem


@pytest.mark.parametrize(
    ("before", "now", "runs", "slower"),
    [
        (60, 90, 5, True),
        (60, 89, 5, False),  # under the ratio
        (5, 10, 5, False),  # double, but only 5 seconds
        (200, 260, 5, False),  # a minute, but only 1.3 times
        (60, 200, 4, False),  # too few runs
    ],
)
def test_slower(before, now, runs, slower):
    assert ctr.Times([now] * runs, [before] * 5).slower is slower
    assert ctr.Times([now] * 5, [before] * runs).slower is slower


def test_new_items_are_not_slower():
    times = ctr.Times([50] * 9, [])
    assert not times.slower
    assert ctr.change(times) == "new"


def test_limits(monkeypatch):
    monkeypatch.setattr(ci_budget, "LIMIT_EXCEPTIONS", {})
    push = ctr.Key(ctr.MEMBER_WORKFLOW, "push", ctr.RUN)
    assert ctr.find_reasons({PR_RUN: ctr.Times([300]), MEMBER_A: ctr.Times([60])}, TODAY) == []
    assert ctr.find_reasons({push: ctr.Times([900])}, TODAY) == []
    [run, member] = ctr.find_reasons({PR_RUN: ctr.Times([301]), MEMBER_A: ctr.Times([61])}, TODAY)
    assert "5m 01s, over the limit of 5m 00s" in run
    assert "member `a` took 1m 01s" in member


def test_exceptions(monkeypatch):
    exception = ci_budget.LimitException(100, "slow", TODAY)
    monkeypatch.setattr(ci_budget, "LIMIT_EXCEPTIONS", {"a": exception})
    measured = {MEMBER_A: ctr.Times([100])}
    assert ctr.find_reasons(measured, TODAY) == []
    [reason] = ctr.find_reasons(measured, TODAY + dt.timedelta(days=1))
    assert "due for review" in reason


def test_render():
    measured = {MEMBER_A: ctr.Times([90] * 5, [30] * 5), PR_RUN: ctr.Times([100])}
    reasons = ctr.find_reasons(measured, dt.date(2026, 1, 1))
    text = ctr.render(measured, reasons, [f"p{n}" for n in range(25)], TODAY)
    assert "| member `a` | 1m 30s (5) | 30s (5) | +1m 00s ⚠️ slower | 1m 00s ⚠️ over |" in text
    assert text.index("| whole run |") < text.index("| member `a` |")
    assert "**Not read: 25**" in text and "- and 5 more" in text
    assert "Nothing to do." not in text
    assert "Nothing to do." in ctr.render({}, [], [], TODAY)


@pytest.mark.parametrize("problems", [[], ["HTTP 403"]])
def test_main_writes_the_outputs(tmp_path, monkeypatch, problems):
    monkeypatch.setattr(ci_budget, "LIMIT_EXCEPTIONS", {})
    monkeypatch.setattr(ctr, "collect", lambda fetch, now: ({}, problems))
    report, output = tmp_path / "report.md", tmp_path / "output"
    assert ctr.main(["--output", str(report), "--github-output", str(output)]) == 0
    assert report.read_text(encoding="utf-8").startswith("# CI time report")
    assert output.read_text(encoding="utf-8") == f"needs_issue={'true' if problems else 'false'}\n"


def test_measured_workflows_and_jobs_exist():
    for workflow in ctr.WORKFLOWS:
        assert (WORKFLOW_DIR / workflow).is_file()
    data = yaml.safe_load((WORKFLOW_DIR / ctr.MEMBER_WORKFLOW).read_text(encoding="utf-8"))
    running = {
        job.get("name", job_id)
        for job_id, job in data["jobs"].items()
        if any("check.run_workspace_tests" in step.get("run", "") for step in job["steps"])
    }
    assert running == set(ci_budget.MEMBER_TEST_JOBS)
