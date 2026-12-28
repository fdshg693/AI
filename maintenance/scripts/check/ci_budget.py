"""Which workspace members CI tests in a job of their own, and how long each may take.

Read by ``check.run_workspace_tests`` and ``check.ci_time_report``. When and how to split
a member out, and when to add an exception, is described in
``maintenance/docs/ci-policy.md``.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

# The ``workspace-tests`` job skips these, so each one needs a job in
# ``.github/workflows/umbrella-check.yml`` that runs it by path
# (``tests/test_run_workspace_tests.py`` checks this).
SEPARATE_JOB_MEMBERS = ("workflow/agentflow-workflows",)

# The jobs of ``umbrella-check.yml`` that run ``check.run_workspace_tests``. The monthly
# report reads the time of each member from their logs.
MEMBER_TEST_JOBS = ("workspace-tests", "auto-refactor-tests")

# Seconds the tests of one member may take in CI. Going over only warns, because the
# time of the same tests varies up to threefold between runs.
MEMBER_LIMIT_SECONDS = 60


# Seconds all the checks of a pull request may take.
PR_LIMIT_SECONDS = 5 * 60

# The monthly report compares the medians of two periods. Slower means both of these: a ratio
# alone would flag 5 seconds becoming 10. With fewer runs in a period it does not compare.
SLOWER_RATIO = 1.5
SLOWER_SECONDS = 30
MIN_RUNS_TO_COMPARE = 5


@dataclass(frozen=True)
class LimitException:
    seconds: int
    reason: str
    review_by: dt.date


# Members allowed to take longer. Past ``review_by`` the run warns.
LIMIT_EXCEPTIONS = {
    "workflow/agentflow-workflows": LimitException(
        seconds=260,
        reason=(
            "Its auto_refactor tests run whole campaigns in cloned repositories, and no single "
            "test stands out. It already runs in a job of its own with 4 workers. CI took 139 to 221 seconds "
            "in 4 runs. Above 260 the job, with its setup, no longer fits in 5 minutes."
        ),
        review_by=dt.date(2027, 6, 30),
    ),
}


def limit_for(member: str) -> int:
    exception = LIMIT_EXCEPTIONS.get(member)
    return exception.seconds if exception else MEMBER_LIMIT_SECONDS
