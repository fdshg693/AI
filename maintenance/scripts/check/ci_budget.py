"""Which workspace members CI tests in a job of their own.

Read by ``check.run_workspace_tests``. When and how to split a member out is
described in ``maintenance/docs/ci-policy.md``.
"""

from __future__ import annotations

# The ``workspace-tests`` job skips these, so each one needs a job in
# ``.github/workflows/umbrella-check.yml`` that runs it by path
# (``tests/test_run_workspace_tests.py`` checks this).
SEPARATE_JOB_MEMBERS = ("maintenance/auto-refactor",)
