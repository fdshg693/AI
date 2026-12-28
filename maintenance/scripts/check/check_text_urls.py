"""Find dead http(s) URLs in the repositories' documents with ``tools/textgraph``.

``--origin DIR`` (the lefthook job) checks only the repository containing DIR, and only the
URLs that its staged change adds. A dead one (404, 410, unknown host, a path missing from the
repository itself) stops the commit. Everything else only prints a warning: a URL that could
not be verified (offline, time limit, 403, 429, ...) depends on somebody else's server, and a
textgraph that cannot run may be an unfinished edit in the ``tools`` working tree.

It is a lefthook job of its own after the ``check`` stage, not a ``precommit check`` task, so
that nothing is sent out before secretlint has passed.

Without ``--origin`` (``just text-urls``) every document of the umbrella and its checked-out
submodules is checked. Other arguments are passed on to ``textgraph urls``, e.g. ``--changed``
or a path relative to the umbrella root.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402
from check.check_text_links import (  # noqa: E402
    ToolFailure,
    staged_report,
    textgraph_command,
    textgraph_env,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
# Must stay below check_text_links.HOOK_TIMEOUT_SECONDS, which kills textgraph and loses the
# dead URLs it has already found.
TIME_LIMIT_SECONDS = 20


def describe(item: dict[str, object]) -> str:
    return f"{item.get('source')}:{item.get('line')}: {item.get('url')} -> {item.get('reason')}"


def check_staged(root: Path, origin: str) -> int:
    try:
        report = staged_report(
            root,
            repo_git.repo_dir(root, origin),
            "urls",
            "--time-limit",
            str(TIME_LIMIT_SECONDS),
            keys=("findings", "unverified"),
        )
    except ToolFailure as exc:
        print(f"warning: URLs were not checked, textgraph failed: {exc}", file=sys.stderr)
        return 0
    # The committing skill's commit.py repeats these lines after a successful commit.
    for item in report["unverified"]:
        print(f"warning: URL not verified: {describe(item)}", file=sys.stderr)
    dead = report["findings"]
    if not dead:
        return 0
    for item in dead:
        print(describe(item), file=sys.stderr)
    print(
        f"error: this commit adds {len(dead)} dead URL(s). Fix the documents above and stage "
        "them. A deliberate placeholder goes in backquotes or in ignore_urls of "
        ".textgraph.toml.",
        file=sys.stderr,
    )
    return 1


def check_all(root: Path, args: list[str]) -> int:
    return subprocess.run(
        textgraph_command("urls", "--recurse-submodules", *args),
        cwd=root,
        env=textgraph_env(root),
        check=False,
    ).returncode


def main(argv: list[str] | None = None) -> int:
    # No -h and no abbreviations: everything but --origin belongs to textgraph.
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    parser.add_argument("--origin", type=Path)
    options, rest = parser.parse_known_args(argv)
    if options.origin is None:
        return check_all(REPO_ROOT, rest)
    try:
        origin = repo_git.resolve_origin(REPO_ROOT, options.origin)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1
    return check_staged(REPO_ROOT, origin)


if __name__ == "__main__":
    sys.exit(main())
