"""Which workspace members CI tests in a job of their own, and how long each may take.

Read by ``check.run_workspace_tests``. When and how to split a member out, and when
to add an exception, is described in ``maintenance/docs/ci-policy.md``.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

# The ``workspace-tests`` job skips these, so each one needs a job in
# ``.github/workflows/umbrella-check.yml`` that runs it by path
# (``tests/test_run_workspace_tests.py`` checks this).
SEPARATE_JOB_MEMBERS = ("maintenance/auto-refactor",)

# Seconds the tests of one member may take in CI. Going over only warns, because the
# time of the same tests varies up to threefold between runs.
MEMBER_LIMIT_SECONDS = 60


@dataclass(frozen=True)
class LimitException:
    seconds: int
    reason: str
    review_by: dt.date


# Members allowed to take longer. Past ``review_by`` the run warns.
LIMIT_EXCEPTIONS = {
    "maintenance/auto-refactor": LimitException(
        seconds=260,
        reason=(
            "Its tests run whole campaigns in cloned repositories, and no single test stands "
            "out. It already runs in a job of its own with 4 workers. CI took 139 to 221 seconds "
            "in 4 runs. Above 260 the job, with its setup, no longer fits in 5 minutes."
        ),
        review_by=dt.date(2027, 6, 30),
    ),
}


def limit_for(member: str) -> int:
    exception = LIMIT_EXCEPTIONS.get(member)
    return exception.seconds if exception else MEMBER_LIMIT_SECONDS
