"""Quiet git-commit wrapper for this repo's lefthook hooks.

Raw ``git commit`` dumps lefthook's per-job execution logs (just / pnpm /
prettier / ruff). This script still runs the same hooks, but prints only
which jobs passed or failed and how to fix failures.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

# lefthook / just / pnpm can emit thousands of lines on a single SKILL.md
# commit. Keep the agent-facing excerpt to a page of signal, not the firehose.
_EXCERPT_MAX_LINES = 20
_EXCERPT_MAX_CHARS = 1600
_STATUS_MAX_LINES = 40
_WARNINGS_MAX_LINES = 10
# lefthook sometimes prints the next job's stderr before that job's header.
_LEAKED_BEFORE_HEADER = 5

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_DURATION_RE = re.compile(r"\s+\([\d.]+ seconds\)\s*$")
_SUMMARY_HEAD_RE = re.compile(r"^summary:\s*\(done in .+\)\s*$", re.IGNORECASE)
_JOB_HEADER_RE = re.compile(r"^[┃│]\s+(.+?)\s+❯\s*$")
_BOX_ONLY_RE = re.compile(r"^[\s─━│┃╭╮╰╯┌┐└┘┄╌━═]+$")
_COMMITTED_RE = re.compile(
    r"^\[(?P<branch>[^\]]+?) (?P<hash>[0-9a-f]{7,})\] (?P<subject>.+)$",
    re.MULTILINE,
)

# What check_text_links.py / check_text_urls.py print when they could not check something.
# They do not stop the commit, so nothing else would tell the caller.
_WARNING_RE = re.compile(r"^warning: (?:links were|URLs were|URL) not .+$", re.MULTILINE)

_SUCCESS_MARKS = ("✓", "✔", "✔️", "√")
_FAIL_MARKS = ("✗", "✘", "🥊", "×")

_FORBIDDEN_GIT_FLAGS = ("--no-verify", "--no-gpg-sign", "-n")

# First matching needle in "failed job name + excerpt" wins.
_REMEDIATIONS: tuple[tuple[tuple[str, ...], str], ...] = (
    (
        # Not the job name: the excerpt of any earlier failure lists it as skipped.
        ("dead URL(s). Fix",),
        "EXCERPT の「文書:行: URL -> 理由」を直してステージする。わざと書いた架空の URL は、"
        "バッククォートで囲むか .textgraph.toml の ignore_urls に足す。"
        " 詳細: maintenance/docs/lefthook-automation.md の「止まったときの対処」",
    ),
    (
        ("text-links-check: failed",),
        "EXCERPT の「文書:行: リンク -> 理由」を直してステージする。untracked はリンク先の"
        " git add し忘れ。移動で切れたものは `textgraph fix --changed --apply` で直せる。"
        " 詳細: maintenance/docs/lefthook-automation.md の「止まったときの対処」",
    ),
    (
        ("skill-changelog-check: failed",),
        "EXCERPT の「文書:行: 理由」を直してステージする。SKILL.md の版上げのステージし忘れでも出る。"
        " 詳細: maintenance/docs/skill-md-commits.md の「CHANGELOG.mdの検査で止まったときの直し方」",
    ),
    (
        ("meta.version bump", "meta.version must be bumped"),
        "meta.version を1つ上げる。一括なら "
        "`just --justfile maintenance/scripts/justfile skill-version-bump`。"
        " 詳細: maintenance/docs/skill-md-commits.md",
    ),
    (
        ("repo-tools consistency", "unregistered", "requires_repo_tools"),
        "repo-tools.yaml に登録するか frontmatter を直す。"
        " 詳細: maintenance/docs/repo-tools-config.md",
    ),
    (
        ("lint-commit-message", "subject-case", "commitlint"),
        "件名を `type(scope): subject` に直す。"
        " Start Case / PascalCase / 全大文字は不可。新しい -m でこのスクリプトを再実行する。",
    ),
    (
        ("secrets", "secretlint"),
        "秘密をファイルから除き、履歴に載せない。フックを飛ばして通さない。",
    ),
    (
        ("format Markdown", "format Python", "prettier", "ruff format"),
        "整形失敗ならツールエラーを直す。差分が増えただけなら lefthook が直している。"
        " git status で確認し、意図しないファイルだけ戻す。",
    ),
    (
        (
            "ensure SKILL.md",
            "skill-versions: failed",
            "skill-descriptions: failed",
            "skill-tags: failed",
        ),
        "バックフィルはコミット元でステージ済みの SKILL.md だけを補完する。"
        " 出力のエラーを直し、git status を見て再ステージしてから再コミット。",
    ),
    (
        ("uv-lock: failed",),
        "`uv lock` が失敗している（uv.lock は元のまま）。原因を直し、`uv lock` と"
        " `git add uv.lock` をしてから再コミット。"
        " 対処: maintenance/docs/lefthook-automation.md の「止まったときの対処」",
    ),
    (
        ("precommit preflight",),
        "フックは何も書かずに止めている（未ステージのマニフェスト変更、パス指定コミット、"
        "gitlink とずれた／未コミットのサブモジュール）。"
        " 対処: maintenance/docs/lefthook-automation.md の「止まったときの対処」",
    ),
    (
        ("bump registered tool manifest", "bump release tool", "tool-version-bump: failed"),
        "登録済みツールのマニフェスト自動バンプが失敗している。"
        " 詳細: maintenance/docs/repo-tools-config.md",
    ),
    (
        ("regenerate", "compile gh-aw", "precommit fix"),
        "生成スクリプトのエラーを直す。生成物を手で直さない。"
        " 詳細: maintenance/docs/lefthook-automation.md",
    ),
)

_DEFAULT_FIX = (
    "エラーを直して必要なら再ステージし、このスクリプトで新しいコミットを行う。"
    " --amend / --no-verify は使わない。"
)
_NEXT_STEP = (
    "直したファイルを git add し、このスクリプトを再実行する。 失敗したコミットを --amend しない。"
)


@dataclass
class HookResult:
    name: str
    ok: bool


@dataclass
class ParsedHooks:
    jobs: list[HookResult] = field(default_factory=list)
    excerpt: str = ""


def strip_ansi(text: str) -> str:
    return _ANSI_RE.sub("", text)


def _is_chrome_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if _BOX_ONLY_RE.match(stripped):
        return True
    if _JOB_HEADER_RE.match(stripped):
        return True
    if _SUMMARY_HEAD_RE.match(stripped):
        return True
    if "lefthook" in stripped.lower() and "hook:" in stripped.lower():
        return True
    return _job_from_summary_line(stripped) is not None


def _job_from_summary_line(line: str) -> HookResult | None:
    stripped = line.strip()
    for mark in _SUCCESS_MARKS:
        prefix = f"{mark} "
        if stripped.startswith(prefix):
            return HookResult(_clean_job_name(stripped[len(prefix) :]), True)
    for mark in _FAIL_MARKS:
        prefix = f"{mark} "
        if stripped.startswith(prefix):
            name = stripped[len(prefix) :]
            name = name.split(":", 1)[0]
            return HookResult(_clean_job_name(name), False)
    return None


def _clean_job_name(name: str) -> str:
    return _DURATION_RE.sub("", name).strip()


def _clip_excerpt(lines: list[str]) -> str:
    kept = [line for line in lines if line.strip()][-_EXCERPT_MAX_LINES:]
    excerpt = "\n".join(kept).strip()
    if len(excerpt) > _EXCERPT_MAX_CHARS:
        excerpt = excerpt[-_EXCERPT_MAX_CHARS:]
        cut = excerpt.find("\n")
        if cut != -1:
            excerpt = excerpt[cut + 1 :]
        excerpt = "(truncated)\n" + excerpt
    return excerpt


def _blocks_by_job_header(pre_lines: list[str]) -> list[tuple[str | None, list[str]]]:
    blocks: list[tuple[str | None, list[str]]] = [(None, [])]
    for line in pre_lines:
        header = _JOB_HEADER_RE.match(line.strip())
        if header:
            # Jobs inside a lefthook group print as "<group> ❯ <job> ❯"; keep the job name.
            blocks.append((header.group(1).split("❯")[-1].strip(), []))
            continue
        if _is_chrome_line(line):
            continue
        name, body = blocks[-1]
        body.append(line.rstrip())
        blocks[-1] = (name, body)
    return blocks


def _excerpt_for_failures(pre_lines: list[str], failed_names: list[str]) -> str:
    blocks = _blocks_by_job_header(pre_lines)
    failed = set(failed_names)
    chosen: list[str] = []
    if failed:
        for idx, (name, body) in enumerate(blocks):
            if name not in failed:
                continue
            if idx > 0:
                prev_body = blocks[idx - 1][1]
                chosen.extend(prev_body[-_LEAKED_BEFORE_HEADER:])
            chosen.extend(body)
    if not chosen:
        chosen = [line.rstrip() for line in pre_lines if not _is_chrome_line(line)]
    return _clip_excerpt(chosen)


def parse_lefthook_output(raw: str) -> ParsedHooks:
    text = strip_ansi(raw).replace("\r\n", "\n")
    lines = text.split("\n")
    summary_idx = next(
        (i for i, line in enumerate(lines) if _SUMMARY_HEAD_RE.match(line.strip())),
        None,
    )
    jobs: list[HookResult] = []
    if summary_idx is not None:
        for line in lines[summary_idx + 1 :]:
            job = _job_from_summary_line(line)
            if job is not None:
                jobs.append(job)
        pre = lines[:summary_idx]
    else:
        pre = lines

    failed_names = [job.name for job in jobs if not job.ok]
    return ParsedHooks(jobs=jobs, excerpt=_excerpt_for_failures(pre, failed_names))


def match_remediation(job_name: str, excerpt: str) -> str:
    haystack = f"{job_name}\n{excerpt}".lower()
    for needles, fix in _REMEDIATIONS:
        if any(needle.lower() in haystack for needle in needles):
            return fix
    return _DEFAULT_FIX


def parse_commit_success(raw: str) -> tuple[str, str] | None:
    match = _COMMITTED_RE.search(strip_ansi(raw))
    if match is None:
        return None
    return match.group("hash"), match.group("subject")


def parse_warnings(raw: str) -> list[str]:
    found = _WARNING_RE.findall(strip_ansi(raw).replace("\r\n", "\n"))
    return list(dict.fromkeys(line.rstrip() for line in found))


def format_report(
    *,
    exit_code: int,
    raw: str,
    hooks: ParsedHooks,
    status: str,
    hook_installed: bool,
) -> str:
    committed = parse_commit_success(raw) if exit_code == 0 else None
    lines: list[str] = []
    if exit_code == 0 and committed is not None:
        lines.append("RESULT: committed")
        lines.append(f"HASH: {committed[0]}")
        lines.append(f"SUBJECT: {committed[1]}")
    elif exit_code == 0:
        lines.append("RESULT: committed")
    else:
        lines.append(f"RESULT: failed (exit {exit_code})")

    lines.append("")
    lines.append("HOOKS:")
    if hooks.jobs:
        for job in hooks.jobs:
            mark = "OK  " if job.ok else "FAIL"
            lines.append(f"  {mark}  {job.name}")
    elif hook_installed:
        if exit_code == 0:
            lines.append("  (lefthook ran, no matching jobs — or summary was empty)")
        else:
            lines.append("  (lefthook summary を解析できなかった)")
    else:
        lines.append("  (lefthook hook が未インストール。`lefthook install` を先に実行する)")

    failed = [job for job in hooks.jobs if not job.ok]
    if exit_code != 0:
        if hooks.excerpt:
            lines.append("")
            lines.append("EXCERPT:")
            lines.extend(f"  {line}" if line else "" for line in hooks.excerpt.split("\n"))
        elif not hooks.jobs:
            fallback = strip_ansi(raw).strip()
            if fallback:
                lines.append("")
                lines.append("OUTPUT:")
                clipped = fallback.split("\n")[-_EXCERPT_MAX_LINES:]
                text = "\n".join(clipped)
                if len(text) > _EXCERPT_MAX_CHARS:
                    text = text[-_EXCERPT_MAX_CHARS:]
                lines.extend(f"  {line}" if line else "" for line in text.split("\n"))
        lines.append("")
        lines.append("FAILED:")
        if failed:
            for job in failed:
                lines.append(f"  - {job.name}")
                lines.append(f"    fix: {match_remediation(job.name, hooks.excerpt)}")
        else:
            lines.append("  - (job name unknown)")
            lines.append(f"    fix: {match_remediation('', hooks.excerpt)}")
        lines.append(f"    next: {_NEXT_STEP}")
    else:
        warnings = parse_warnings(raw)
        if warnings:
            lines.append("")
            lines.append("WARNINGS: (コミットは成功。確かめられなかったもの)")
            lines.extend(f"  {line}" for line in warnings[:_WARNINGS_MAX_LINES])
            extra = len(warnings) - _WARNINGS_MAX_LINES
            if extra > 0:
                lines.append(f"  ... ({extra} more)")
        lines.append("")
        lines.append(
            "NOTE: lefthook 後に生成物・整形結果が残留した場合は、そのファイルだけをステージして"
            " このラッパーで追加コミットする。"
        )

    if status.strip():
        lines.append("")
        lines.append("STATUS:")
        status_lines = status.replace("\r\n", "\n").strip().split("\n")
        lines.extend(f"  {line}" for line in status_lines[:_STATUS_MAX_LINES])
        extra = len(status_lines) - _STATUS_MAX_LINES
        if extra > 0:
            lines.append(f"  ... ({extra} more)")
    return "\n".join(lines) + "\n"


def _run_git(args: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=check,
        capture_output=True,
    )


def _decode(proc: subprocess.CompletedProcess[bytes]) -> str:
    merged = (proc.stdout or b"") + (proc.stderr or b"")
    return merged.decode("utf-8", errors="replace")


def find_repo_root(cwd: Path) -> Path:
    proc = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            "git リポジトリの中で実行する。"
            f" ({_decode(proc).strip() or 'git rev-parse --show-toplevel failed'})"
        )
    return Path(_decode(proc).strip())


def hooks_use_lefthook(repo_root: Path) -> bool:
    proc = subprocess.run(
        ["git", "rev-parse", "--git-path", "hooks/pre-commit"],
        cwd=repo_root,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return False
    hook_path = Path(_decode(proc).strip())
    if not hook_path.is_absolute():
        hook_path = repo_root / hook_path
    try:
        text = hook_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return "lefthook" in text.lower()


def _has_message_arg(git_args: list[str]) -> bool:
    message_flags = {
        "-m",
        "--message",
        "-F",
        "--file",
        "-C",
        "--reuse-message",
        "-c",
        "--reedit-message",
        "--fixup",
        "--squash",
    }
    for arg in git_args:
        name = arg.split("=", 1)[0]
        if name in message_flags:
            return True
    return False


def _refuse_forbidden(git_args: list[str]) -> str | None:
    for arg in git_args:
        name = arg.split("=", 1)[0]
        if name in _FORBIDDEN_GIT_FLAGS:
            return f"拒否: `{name}` は使わない。フックを直してからこのスクリプトを再実行する。"
    return None


# git commit options that take their value from the next argument.
_VALUE_SHORT = "mFCct"
_VALUE_LONG = (
    "--message",
    "--file",
    "--reuse-message",
    "--reedit-message",
    "--template",
    "--fixup",
    "--squash",
    "--author",
    "--date",
    "--cleanup",
    "--trailer",
)
# These choose the committed content in a way the index alone does not show.
_PARTIAL_LONG = ("--only", "--include", "--patch", "--interactive", "--pathspec-from-file")


def _commit_scope(git_args: list[str]) -> str | None:
    """What the commit records: ``"index"``, ``"all"`` (``-a``), or None if unclear (paths etc.)."""
    scope = "index"
    i = 0
    while i < len(git_args):
        arg = git_args[i]
        i += 1
        if arg.startswith("--"):
            name, has_value, _ = arg.partition("=")
            if arg == "--" and i == len(git_args):
                break
            if arg == "--" or name in _PARTIAL_LONG:
                return None
            if name == "--all":
                scope = "all"
            elif name in _VALUE_LONG and not has_value:
                i += 1
        elif arg.startswith("-") and arg != "-":
            for pos, char in enumerate(arg[1:], start=1):
                if char in "oip":
                    return None
                if char == "a":
                    scope = "all"
                elif char in _VALUE_SHORT:
                    if pos == len(arg) - 1:
                        i += 1
                    break
                elif char in "uS":  # the rest of the argument is an optional value
                    break
        else:
            return None
    return scope


def dirty_gitlinks(repo_root: Path, scope: str) -> list[tuple[str, list[str]]]:
    """Gitlinks to be committed whose submodule makes lefthook stop before its first job.

    lefthook hides unstaged changes of every path that is changed both in the
    index and in the working tree, which fails for a submodule. For git that
    includes untracked files in the submodule and a HEAD other than the staged
    gitlink. Returns ``(path, reasons)``.
    """
    proc = _run_git(["status", "--porcelain=v2", "--no-renames", "-z"], repo_root, check=False)
    if proc.returncode != 0:
        return []
    found: list[tuple[str, list[str]]] = []
    for entry in proc.stdout.decode("utf-8", errors="replace").split("\0"):
        # 1 <XY> <S<c><m><u>> <mH> <mI> <mW> <hH> <hI> <path>
        fields = entry.split(" ", 8)
        if fields[0] != "1" or len(fields) != 9 or fields[4] != "160000":
            continue
        xy, sub, path = fields[1], fields[2], fields[8]
        moved, modified, untracked = sub[1] == "C", sub[2] == "M", sub[3] == "U"
        staged = xy[0] != "."
        if scope == "all":
            # `git commit -a` stages the submodule's HEAD first, so only its own changes remain.
            staged = staged or moved
            moved = False
        reasons = [
            text
            for hit, text in (
                (modified, "未コミットの変更がある"),
                (untracked, "未追跡のファイルがある"),
                (moved, "HEAD がステージした gitlink と違う"),
            )
            if hit
        ]
        if staged and reasons:
            found.append((path, reasons))
    return found


def _refuse_dirty_gitlinks(git_args: list[str], repo_root: Path) -> str | None:
    scope = _commit_scope(git_args)
    if scope is None or not hooks_use_lefthook(repo_root):
        return None
    dirty = dirty_gitlinks(repo_root, scope)
    if not dirty:
        return None
    lines = ["拒否: コミットに入るサブモジュールが汚れている（git commit は起動していない）。"]
    lines.extend(f"  - {path}: {'、'.join(reasons)}" for path, reasons in dirty)
    lines.append(
        "fix: 変更・未追跡ファイルはサブモジュールの中でコミットするか退避する。"
        "HEAD が違うときは `git add <サブモジュール>` でステージし直す。"
        "そのあとこのスクリプトを再実行する。"
    )
    lines.append(
        "理由: このまま進めると lefthook が `Failed to save unstaged changes` で止まる。"
        " 詳細: maintenance/docs/lefthook-automation.md の「止まったときの対処」"
    )
    return "\n".join(lines)


def commit(git_args: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
    repo_root = find_repo_root(cwd or Path.cwd())
    refused = _refuse_forbidden(git_args)
    if refused:
        return 2, refused + "\n", ""
    if not _has_message_arg(git_args):
        return 2, "拒否: `-m`（または `-F` / `--fixup` 等）が必要。エディタは開かない。\n", ""
    refused = _refuse_dirty_gitlinks(git_args, repo_root)
    if refused:
        return 2, refused + "\n", ""

    env = os.environ.copy()
    # lefthook 2.1.12+ respects this. 2.1.9 still prints execution logs;
    # the report formatter hides them either way. The execution output is needed for the
    # warnings of jobs that succeed (parse_warnings).
    env.setdefault("LEFTHOOK_OUTPUT", "summary,failure,execution,execution_out")

    proc = subprocess.run(
        ["git", "commit", *git_args],
        cwd=repo_root,
        env=env,
        capture_output=True,
    )
    raw = _decode(proc)
    hooks = parse_lefthook_output(raw)
    status_proc = _run_git(["status", "--short"], repo_root, check=False)
    status = _decode(status_proc)
    report = format_report(
        exit_code=proc.returncode,
        raw=raw,
        hooks=hooks,
        status=status,
        hook_installed=hooks_use_lefthook(repo_root),
    )
    return proc.returncode, report, raw


def _self_test_gitlinks() -> None:
    for args, scope in (
        (["-m", "x"], "index"),
        (["-m", "-a"], "index"),
        (["-ma"], "index"),
        (["--message=x", "--amend"], "index"),
        (["-m", "x", "-a"], "all"),
        (["-am", "x"], "all"),
        (["--all", "-m", "x"], "all"),
        (["-m", "x", "--", "sub"], None),
        (["-m", "x", "sub"], None),
        (["-o", "-m", "x", "sub"], None),
    ):
        assert _commit_scope(args) == scope, (args, scope)

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp) / "top"
        sub = root / "sub"

        def git(cwd: Path, *args: str) -> None:
            identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
            safe = ["-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"]
            _run_git([*identity, *safe, *args], cwd)

        for repo in (root, sub):
            repo.mkdir()
            git(repo, "init", "-q")
            (repo / "f").write_text("1\n", encoding="utf-8")
            git(repo, "add", "f")
            git(repo, "commit", "-q", "-m", "init")
        # A bare gitlink (no .gitmodules) is enough for git status.
        git(root, "add", "sub")
        git(root, "commit", "-q", "-m", "add sub")

        def reasons(scope: str) -> list[int]:
            return [len(found) for _, found in dirty_gitlinks(root, scope)]

        # A dirty submodule whose gitlink is not committed does not stop lefthook.
        (sub / "new").write_text("1\n", encoding="utf-8")
        assert reasons("index") == [] and reasons("all") == []
        (sub / "new").unlink()

        git(sub, "commit", "-q", "--allow-empty", "-m", "next")
        assert reasons("index") == [] and reasons("all") == []
        (sub / "new").write_text("1\n", encoding="utf-8")
        assert reasons("index") == [] and reasons("all") == [1]

        git(root, "add", "sub")
        assert reasons("index") == [1] and reasons("all") == [1]
        (sub / "f").write_text("2\n", encoding="utf-8")
        assert reasons("index") == [2]
        git(sub, "add", "-A")
        git(sub, "commit", "-q", "-m", "more")
        assert reasons("index") == [1] and reasons("all") == []

        hook = root / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\n# lefthook\nexit 1\n", encoding="utf-8")
        _run_git(["config", "core.hooksPath", str(hook.parent)], root)
        code, report, _ = commit(["-m", "x"], root)
        assert code == 2 and "- sub: HEAD" in report, report
        git(root, "add", "sub")
        assert _refuse_dirty_gitlinks(["-m", "x"], root) is None


def self_test() -> int:
    _self_test_gitlinks()
    sample = """
╭──────────────────────────────────────╮
│ lefthook  v2.1.9   hook:  pre-commit │
╰──────────────────────────────────────╯
┃  ok-job ❯
ok-stdout

fail-stderr
┃  fail-job ❯
fail-stdout

exit status 1
  ────────────────────────────────────
summary: (done in 0.15 seconds)
✓ ok-job (0.03 seconds)
✗ fail-job (0.04 seconds)
"""
    hooks = parse_lefthook_output(sample)
    assert [job.name for job in hooks.jobs] == ["ok-job", "fail-job"], hooks.jobs
    assert hooks.jobs[0].ok and not hooks.jobs[1].ok
    assert "fail-stdout" in hooks.excerpt
    assert "ok-job ❯" not in hooks.excerpt
    assert "lefthook" not in hooks.excerpt.lower()
    assert split_argv(["-m", "feat(x): y"])[3] == ["-m", "feat(x): y"]
    assert split_argv(["--full-output", "-m", "x"])[0] is True
    assert split_argv(["--no-verify", "-m", "x"])[3] == ["--no-verify", "-m", "x"]

    colored = (
        "summary: (done in 1.00 seconds)\n"
        "\x1b[32m✔️ check SKILL.md meta.version bump (0.10 seconds)\x1b[m\n"
    )
    bumped = parse_lefthook_output(colored)
    assert len(bumped.jobs) == 1
    assert bumped.jobs[0].name == "check SKILL.md meta.version bump"
    assert bumped.jobs[0].ok

    fix = match_remediation("check SKILL.md meta.version bump", "meta.version must be bumped")
    assert "skill-version-bump" in fix

    grouped = """
┃  check ❯ maintenance/scripts precommit check ❯
meta.version must be bumped when SKILL.md content changes:
[precommit] skill-version-bump-check: FAILED (1) in 0.09s
  ────────────────────────────────────
summary: (done in 1.00 seconds)
✗ check (0.50 seconds)
  ✗ maintenance/scripts precommit check (0.40 seconds)
"""
    grouped_hooks = parse_lefthook_output(grouped)
    assert "meta.version must be bumped" in grouped_hooks.excerpt, grouped_hooks.excerpt
    fix = match_remediation("maintenance/scripts precommit check", grouped_hooks.excerpt)
    assert "skill-version-bump" in fix
    fix = match_remediation(
        "maintenance/scripts precommit fix", "[precommit] tool-version-bump: FAILED (1)"
    )
    assert "マニフェスト" in fix
    fix = match_remediation(
        "maintenance/scripts precommit check",
        "check.scan_staged_secrets\n[precommit] text-links-check: FAILED (1) in 1.00s",
    )
    assert "git add し忘れ" in fix
    fix = match_remediation(
        "maintenance/scripts precommit check",
        "check.scan_staged_secrets\n[precommit] skill-changelog-check: FAILED (1) in 0.05s",
    )
    assert "CHANGELOG.md" in fix
    fix = match_remediation(
        "check new URLs",
        "docs/a.md:1: https://a.dev/prettier/precommit-fix -> HTTP 404\n"
        "error: this commit adds 1 dead URL(s). Fix the documents above",
    )
    assert "ignore_urls" in fix
    fix = match_remediation(
        "maintenance/scripts precommit preflight", "│  check new URLs (skip) broken pipe"
    )
    assert "ignore_urls" not in fix and "preflight" not in fix, fix

    report = format_report(
        exit_code=1,
        raw=sample,
        hooks=hooks,
        status=" M lefthook.yml",
        hook_installed=True,
    )
    assert "RESULT: failed" in report
    assert "FAIL  fail-job" in report
    assert "OK    ok-job" in report
    assert "EXCERPT:" in report
    assert "STATUS:" in report

    unverified = "warning: URL not verified: a.md:1: https://a.dev/{} -> HTTP 429\n"
    warned = "warning: LF will be replaced by CRLF\n" + "".join(
        unverified.format(n) for n in range(_WARNINGS_MAX_LINES + 2)
    )
    report = format_report(
        exit_code=0,
        raw=warned,
        hooks=parse_lefthook_output(warned),
        status="",
        hook_installed=True,
    )
    assert "https://a.dev/0 -> HTTP 429" in report and "(2 more)" in report, report
    assert "CRLF" not in report
    print("self-test: ok")
    return 0


_USAGE = """\
git commit を lefthook フック付きで実行し、成功/失敗ジョブと直し方だけを返す。

  python maintenance/plugin/skills/committing/scripts/commit.py -m "type(scope): subject"

ラッパー自身のフラグは先頭だけ見る。それ以降は git commit に渡す。
  --full-output   lefthook 生ログも報告の後に出す（通常は不要）
  -h, --help      この説明
"""


def split_argv(argv: list[str]) -> tuple[bool, bool, bool, list[str]]:
    """Return (full_output, self_test, show_help, git_args).

    argparse は ``-m`` / ``--no-verify`` を未知オプションとして拒否するので、
    自前フラグは先頭からのみ剥がし、残りを git に渡す。
    """
    full_output = False
    self_test = False
    show_help = False
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("-h", "--help"):
            show_help = True
            i += 1
            continue
        if arg == "--full-output":
            full_output = True
            i += 1
            continue
        if arg == "--self-test":
            self_test = True
            i += 1
            continue
        if arg == "--":
            return full_output, self_test, show_help, argv[i + 1 :]
        return full_output, self_test, show_help, argv[i:]
    return full_output, self_test, show_help, []


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    full_output, want_self_test, show_help, git_args = split_argv(argv)
    if want_self_test:
        return self_test()
    if show_help:
        sys.stdout.write(_USAGE)
        return 0

    try:
        exit_code, report, raw = commit(git_args)
    except RuntimeError as exc:
        sys.stderr.write(f"{exc}\n")
        return 2

    sys.stdout.write(report)
    if full_output and raw:
        sys.stdout.write("\n--- lefthook raw ---\n")
        sys.stdout.write(strip_ansi(raw))
        if not raw.endswith("\n"):
            sys.stdout.write("\n")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
