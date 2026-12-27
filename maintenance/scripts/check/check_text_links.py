"""Find broken local links in the repositories' documents with ``tools/textgraph``.

Inside a hook (``precommit check`` sets the origin) only the repository being committed is
checked, and only the links that the staged change breaks are reported. They stop the
commit. A textgraph that cannot run (missing submodule, a syntax error while somebody edits
it, a crash) only prints a warning: the hook runs the code in the ``tools`` working tree, and
an unfinished edit there must not stop everybody's commits. Python exits with 1 for an
uncaught exception too, so the JSON on stdout decides, not the exit code.

Outside a hook (CI, ``just text-links``) every document of the umbrella and its checked-out
submodules is checked, and any failure is an error. Arguments are passed on to
``textgraph check``, e.g. ``--changed`` or a path relative to the umbrella root.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import repo_git  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
TEXTGRAPH = Path("tools/textgraph")
# Far above the usual second or two; a hang must not block the commit.
HOOK_TIMEOUT_SECONDS = 60

HINTS = {
    "untracked": "the file exists; run `git add` for it",
    "stale-pointer": "the submodule has it; run `git add` for the submodule",
}


class ToolFailure(RuntimeError):
    """textgraph did not give an answer."""


def textgraph_command(*args: str) -> list[str]:
    # -P: do not import modules from the repository being checked (the current directory).
    return [sys.executable, "-X", "utf8", "-P", "-m", "textgraph", *args]


def textgraph_env(root: Path) -> dict[str, str]:
    # GIT_INDEX_FILE stays: `git commit -a` and `git commit -- <path>` commit a temporary
    # index. textgraph itself drops it for the other repositories it looks into.
    return {**os.environ, "PYTHONPATH": str(root / TEXTGRAPH)}


def staged_report(
    root: Path, repo: Path, command: str, *args: str, keys: tuple[str, ...] = ("findings",)
) -> dict[str, list[dict[str, object]]]:
    """The lists under ``keys`` that ``textgraph <command> --staged --json`` reports."""
    if not (root / TEXTGRAPH / "textgraph").is_dir():
        raise ToolFailure(f"{TEXTGRAPH.as_posix()} is not checked out (`just sub-init`)")
    try:
        result = subprocess.run(
            textgraph_command(command, "--staged", "--json", *args),
            cwd=repo,
            env=textgraph_env(root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=HOOK_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ToolFailure(str(exc)) from exc
    try:
        data = json.loads(result.stdout)
        report = {key: data[key] for key in keys}
    except (ValueError, KeyError, TypeError) as exc:
        detail = result.stderr.strip() or f"exit code {result.returncode} without JSON"
        raise ToolFailure(detail) from exc
    for items in report.values():
        if not isinstance(items, list) or not all(isinstance(item, dict) for item in items):
            raise ToolFailure("unexpected JSON")
    return report


def describe(finding: dict[str, object]) -> str:
    status = str(finding.get("status"))
    line = f"{finding.get('source')}:{finding.get('line')}: {finding.get('raw')} -> {status}"
    suggested = finding.get("suggested")
    if isinstance(suggested, list) and suggested:
        line += f": {', '.join(map(str, suggested))}"
    elif status in HINTS:
        line += f" ({HINTS[status]})"
    return line


def check_staged(root: Path, origin: str) -> int:
    try:
        findings = staged_report(root, repo_git.repo_dir(root, origin), "check")["findings"]
    except ToolFailure as exc:
        print(f"warning: links were not checked, textgraph failed: {exc}", file=sys.stderr)
        return 0
    if not findings:
        return 0
    for finding in findings:
        print(describe(finding), file=sys.stderr)
    print(
        f"error: this commit breaks {len(findings)} link(s). Fix the documents above and stage "
        "them; `textgraph fix --changed --apply` repairs links to moved files. A deliberate "
        "placeholder goes in backquotes or in ignore_targets of .textgraph.toml.",
        file=sys.stderr,
    )
    return 1


def check_all(root: Path, args: list[str]) -> int:
    return subprocess.run(
        textgraph_command("check", "--recurse-submodules", *args),
        cwd=root,
        env=textgraph_env(root),
        check=False,
    ).returncode


def main(argv: list[str] | None = None) -> int:
    origin = repo_git.hook_origin()
    if origin is not None:
        return check_staged(REPO_ROOT, origin)
    return check_all(REPO_ROOT, sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
