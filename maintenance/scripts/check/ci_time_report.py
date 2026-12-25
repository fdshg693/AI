"""Report how long CI takes, and what went over its limit or became slower.

Reads the successful runs of the last 30 days and of the 30 days before from the GitHub API
(``gh api``), and compares the medians, for pull requests and pushes separately:

- the whole run and each job: the start and end times in the API
- each workspace member: the ``<member>: ok in 12s`` lines that ``check.run_workspace_tests``
  writes to the job logs, in the newest runs only

Nothing is written but the report. ``needs_issue=true`` when:

- the median of a pull request run is over ``PR_LIMIT_SECONDS``
- the median of a member is over its limit
- a median became slower (``SLOWER_RATIO`` and ``SLOWER_SECONDS``)
- an exception to a limit is past its ``review_by``
- something could not be read (a gap must not look like "no problems")

The limits are in ``check.ci_budget``. Run with ``just ci-time-report``; the monthly run is
.github/workflows/ci-time-report.yml. See maintenance/docs/ci-policy.md.
"""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import subprocess
import sys
from collections import defaultdict
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from urllib.parse import urlencode

from check import ci_budget
from check.run_workspace_tests import parse_line

REPO_ROOT = Path(__file__).resolve().parents[3]
POLICY_DOC = "maintenance/docs/ci-policy.md"
MEMBER_WORKFLOW = "umbrella-check.yml"
WORKFLOWS = (MEMBER_WORKFLOW, "skill-site.yml", "openrouter-site.yml", "tools-site.yml")
# Apart, because a push also deploys.
EVENTS = {"pull_request": "pull requests", "push": "pushes to main"}
PERIOD = dt.timedelta(days=30)
MEMBER_RUNS = 10  # per event and period; each run has a log per job in MEMBER_TEST_JOBS
PER_PAGE = 100
MAX_PROBLEMS_SHOWN = 20

RUN, JOB, MEMBER = "whole run", "job", "member"

Fetch = Callable[[str], str]


@dataclass(frozen=True)
class Run:
    id: int
    workflow: str
    event: str
    current: bool  # in the last period, not in the one before
    created: dt.datetime
    started: dt.datetime  # of the latest attempt


@dataclass(frozen=True)
class Job:
    id: int
    name: str
    started: dt.datetime
    completed: dt.datetime

    @property
    def seconds(self) -> float:
        return (self.completed - self.started).total_seconds()


@dataclass(frozen=True)
class Key:
    workflow: str
    event: str
    kind: str
    name: str = ""

    def __str__(self) -> str:
        subject = f"{self.kind} `{self.name}`" if self.name else self.kind
        return f"`{self.workflow}`, {EVENTS[self.event]}: {subject}"


@dataclass
class Times:
    current: list[float] = field(default_factory=list)
    previous: list[float] = field(default_factory=list)

    def add(self, run: Run, seconds: float) -> None:
        (self.current if run.current else self.previous).append(seconds)

    @property
    def comparable(self) -> bool:
        return min(len(self.current), len(self.previous)) >= ci_budget.MIN_RUNS_TO_COMPARE

    @property
    def slower(self) -> bool:
        if not self.comparable:
            return False
        now, before = median(self.current), median(self.previous)
        return now >= before * ci_budget.SLOWER_RATIO and now - before >= ci_budget.SLOWER_SECONDS


Measured = dict[Key, Times]


# --- Reading ------------------------------------------------------------------


@functools.cache
def gh_api_options() -> tuple[str, ...]:
    """Newer versions of ``gh`` refuse to print the color codes in job logs without this option,
    and older ones do not know it. The output is never shown in a terminal."""
    option = "--allow-escape-sequences"
    result = subprocess.run(
        ["gh", "api", "--help"], capture_output=True, encoding="utf-8", errors="replace", timeout=30
    )
    return (option,) if option in result.stdout else ()


def gh_api(path: str) -> str:
    """The response body. ``gh`` fills in {owner}/{repo} from the git remote."""
    result = subprocess.run(
        ["gh", "api", *gh_api_options(), path],
        cwd=REPO_ROOT,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    if result.returncode:
        lines = result.stderr.strip().splitlines() or [f"exit {result.returncode}"]
        raise RuntimeError(lines[-1][:300])
    return result.stdout


def parse_time(value: str) -> dt.datetime:
    return dt.datetime.fromisoformat(value)


def list_runs(fetch: Fetch, workflow: str, event: str, now: dt.datetime) -> list[Run]:
    """The successful runs of both periods, newest first."""
    query = {
        "status": "success",
        "event": event,
        "created": f">={(now - 2 * PERIOD).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        "per_page": PER_PAGE,
    }
    rows: dict[int, dict] = {}  # by ID: a run that ends meanwhile shifts the pages
    page = 1
    while True:
        params = urlencode({**query, "page": page})
        data = json.loads(
            fetch(f"repos/{{owner}}/{{repo}}/actions/workflows/{workflow}/runs?{params}")
        )
        rows.update((row["id"], row) for row in data["workflow_runs"])
        if len(data["workflow_runs"]) < PER_PAGE:
            break
        page += 1
    if len(rows) < data["total_count"]:  # GitHub returns at most 1000
        raise ValueError(f"only {len(rows)} of {data['total_count']} runs were returned")
    runs = [
        Run(
            id=row["id"],
            workflow=workflow,
            event=event,
            current=parse_time(row["created_at"]) >= now - PERIOD,
            created=parse_time(row["created_at"]),
            started=parse_time(row["run_started_at"]),
        )
        for row in rows.values()
    ]
    return sorted(runs, key=lambda run: run.created, reverse=True)


def list_jobs(fetch: Fetch, run: Run) -> list[Job]:
    """The jobs that ran; a job skipped by its ``if`` has no time to measure."""
    data = json.loads(
        fetch(f"repos/{{owner}}/{{repo}}/actions/runs/{run.id}/jobs?per_page={PER_PAGE}")
    )
    return [
        Job(row["id"], row["name"], parse_time(row["started_at"]), parse_time(row["completed_at"]))
        for row in data["jobs"]
        if row["conclusion"] == "success"
    ]


def member_times(log: str) -> dict[str, int]:
    results = (parse_line(line) for line in log.splitlines())
    return {result.member: result.seconds for result in results if result and not result.code}


def run_seconds(run: Run, jobs: list[Job]) -> float | None:
    """From the start of the run to the end of its last job.

    None when only some jobs were re-run: the others kept the times of the earlier attempt,
    so no attempt shows how long the whole run takes.
    """
    if not jobs or any(job.started < run.started for job in jobs):
        return None
    return (max(job.completed for job in jobs) - run.started).total_seconds()


def collect(fetch: Fetch, now: dt.datetime) -> tuple[Measured, list[str]]:
    """Every measured time, and what could not be read."""
    measured: Measured = defaultdict(Times)
    problems: list[str] = []

    def attempt[T](label: str, call: Callable[[], T]) -> T | None:
        try:
            return call()
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            RuntimeError,
            subprocess.SubprocessError,
        ) as exc:
            problems.append(f"{label}: {str(exc).strip() or type(exc).__name__}")
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        listed = pool.map(
            lambda pair: attempt(
                f"{pair[0]}, {EVENTS[pair[1]]}: runs", lambda: list_runs(fetch, *pair, now)
            ),
            [(workflow, event) for workflow in WORKFLOWS for event in EVENTS],
        )
        runs = [run for group in listed for run in group or []]
        jobs_of = dict(
            zip(
                runs,
                pool.map(
                    lambda run: attempt(
                        f"{run.workflow}, run {run.id}: jobs", lambda: list_jobs(fetch, run)
                    ),
                    runs,
                ),
            )
        )

        for run, jobs in jobs_of.items():
            if jobs is None:
                continue
            total = run_seconds(run, jobs)
            if total is not None:
                measured[Key(run.workflow, run.event, RUN)].add(run, total)
            for job in jobs:
                measured[Key(run.workflow, run.event, JOB, job.name)].add(run, job.seconds)

        samples: dict[tuple[str, bool], list[Run]] = defaultdict(list)
        for run in runs:  # newest first within an event
            group = samples[run.event, run.current]
            if run.workflow == MEMBER_WORKFLOW and len(group) < MEMBER_RUNS:
                group.append(run)
        logs = [
            (run, job)
            for group in samples.values()
            for run in group
            for job in jobs_of[run] or []
            if job.name in ci_budget.MEMBER_TEST_JOBS
        ]
        texts = pool.map(
            lambda pair: attempt(
                f"{MEMBER_WORKFLOW}, run {pair[0].id}: log of {pair[1].name}",
                lambda: fetch(f"repos/{{owner}}/{{repo}}/actions/jobs/{pair[1].id}/logs"),
            ),
            logs,
        )
        found: set[tuple[str, bool]] = set()
        for (run, _job), text in zip(logs, texts):
            for member, seconds in member_times(text or "").items():
                measured[Key(MEMBER_WORKFLOW, run.event, MEMBER, member)].add(run, seconds)
                found.add((run.event, run.current))

    for (event, current), group in samples.items():
        # Runs from before the test jobs existed have nothing to read, which is no problem in
        # the earlier period. In the last one, it means that the jobs were renamed.
        expected = current or any(run.event == event and not run.current for run, _ in logs)
        if group and expected and (event, current) not in found:
            period = "last" if current else "previous"
            problems.append(
                f"{MEMBER_WORKFLOW}, {EVENTS[event]}: no member times in the logs of the "
                f"{len(group)} newest runs of the {period} 30 days"
            )
    return dict(measured), sorted(problems)


# --- Report -------------------------------------------------------------------


def show(seconds: float) -> str:
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes}m {rest:02}s" if minutes else f"{rest}s"


def limit_of(key: Key) -> int | None:
    if key.kind == MEMBER:
        return ci_budget.limit_for(key.name)
    if key.kind == RUN and key.event == "pull_request":
        return ci_budget.PR_LIMIT_SECONDS
    return None


def find_reasons(measured: Measured, today: dt.date) -> list[str]:
    """What needs an issue."""
    reasons = []
    for key, times in measured.items():
        if not times.current:
            continue
        now = median(times.current)
        limit = limit_of(key)
        if limit is not None and now > limit:
            reasons.append(f"{key} took {show(now)}, over the limit of {show(limit)}")
        if times.slower:
            reasons.append(f"{key} became slower: {show(median(times.previous))} → {show(now)}")
    for member, exception in ci_budget.LIMIT_EXCEPTIONS.items():
        if today > exception.review_by:
            reasons.append(
                f"the exception to the time limit of `{member}` was due for review by "
                f"{exception.review_by}"
            )
    return reasons


def change(times: Times) -> str:
    if not times.previous:
        return "new"
    if not times.comparable:
        return "too few runs"
    difference = round(median(times.current)) - round(median(times.previous))
    sign = "+" if difference > 0 else "-" if difference < 0 else "±"
    return f"{sign}{show(abs(difference))}" + (" ⚠️ slower" if times.slower else "")


def cell(values: list[float]) -> str:
    return f"{show(median(values))} ({len(values)})" if values else ""


def table(rows: dict[Key, Times]) -> list[str]:
    out = [
        "| | Last 30 days | 30 days before | Change | Limit |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    order = (RUN, JOB, MEMBER)
    for key, times in sorted(
        rows.items(), key=lambda row: (order.index(row[0].kind), -median(row[1].current))
    ):
        limit = limit_of(key)
        over = limit is not None and median(times.current) > limit
        name = f"{key.kind} `{key.name}`" if key.name else key.kind
        out.append(
            f"| {name} | {cell(times.current)} | {cell(times.previous)} | {change(times)} "
            f"| {show(limit) if limit is not None else ''}{' ⚠️ over' if over else ''} |"
        )
    return out


def render(measured: Measured, reasons: list[str], problems: list[str], today: dt.date) -> str:
    out = [f"# CI time report ({today})", ""]
    if problems:
        out += [f"**Not read: {len(problems)}** (see below)", ""]
    if reasons:
        out += ["Needs attention:", "", *(f"- {reason}" for reason in reasons), ""]
        out.append(f"What to do: `{POLICY_DOC}`.")
    elif not problems:
        out.append("Nothing to do.")
    if problems:
        out += ["", "## Not read", ""]
        out += ["These could not be read, so problems there would not show up in this report.", ""]
        out += [f"- {' '.join(problem.split())}" for problem in problems[:MAX_PROBLEMS_SHOWN]]
        if len(problems) > MAX_PROBLEMS_SHOWN:
            out.append(f"- and {len(problems) - MAX_PROBLEMS_SHOWN} more")
    out += ["", "## Times", ""]
    out.append(
        "Medians of the successful runs, with the number of runs in parentheses. Member times "
        f"come from the {MEMBER_RUNS} newest runs of each period."
    )
    for workflow in WORKFLOWS:
        for event, label in EVENTS.items():
            rows = {
                key: times
                for key, times in measured.items()
                if (key.workflow, key.event) == (workflow, event) and times.current
            }
            out += ["", f"### `{workflow}`: {label}", ""]
            out += table(rows) if rows else ["No times in the last 30 days."]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, help="write the Markdown here (default: stdout)")
    parser.add_argument(
        "--github-output", type=Path, help="append needs_issue=true|false to this file"
    )
    args = parser.parse_args(argv)
    now = dt.datetime.now(dt.UTC)
    measured, problems = collect(gh_api, now)
    reasons = find_reasons(measured, now.date())
    text = render(measured, reasons, problems, now.date())
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text)
    result = bool(reasons or problems)
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as fh:
            fh.write(f"needs_issue={'true' if result else 'false'}\n")
    print(f"needs_issue={result} ({len(problems)} not read)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
