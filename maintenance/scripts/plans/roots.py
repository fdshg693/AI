"""Where plans live: ``plans/`` directly under the umbrella and each checked-out submodule.

Only real folders count. A submodule's ``plans`` that is a link (``.links.yaml``) shows
the umbrella's plans again, and ``templates/core/plans`` is the template, not a plan.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath

import repo_git
from links.fs import is_link_like

PLANS = "plans"
# The one copy of the scripts; submodules hold only their plans.
LINTER = f"{PLANS}/lint_plans.py"
LOCKER = f"{PLANS}/plan_lock.py"


def plan_roots(root: Path) -> list[str]:
    """Umbrella-relative posix paths of the plan folders, the umbrella's first."""
    candidates = [PLANS, *(f"{sub}/{PLANS}" for sub in sorted(repo_git.submodule_paths(root)))]
    return [rel for rel in candidates if (root / rel).is_dir() and not is_link_like(root / rel)]


def plan_root_of(rel_posix: str, roots: list[str]) -> str | None:
    """The plan folder that holds the umbrella-relative path, or None."""
    path = PurePosixPath(rel_posix)
    return next((item for item in roots if PurePosixPath(item) in path.parents), None)
