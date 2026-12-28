#!/usr/bin/env python3
"""Lock a plan on the git remote, so that two machines do not work on it at the same time.

Usage:
    uv run plans/plan_lock.py list
    uv run plans/plan_lock.py acquire plans/foo [--resume] [--agent NAME] [--session TEXT]
    uv run plans/plan_lock.py release plans/foo
    uv run plans/plan_lock.py takeover plans/foo --from OWNER --lock ID
    uv run plans/plan_lock.py delete plans/foo

A lock is the ref `refs/plan-locks/{plans folder}/{plan name}` on the remote (`--remote`, default
`origin`) of the repository the plan is in. It points at a parentless commit of the empty tree
whose message is the record in JSON. Every change is a push conditional on the value read before
it, so of two simultaneous changes only one succeeds. Nothing else is pushed.

**Everyone who can read the repository can read the record**: owner, branch, agent, start time,
state, last commit, and the session name if given. Host and user names are not recorded.
The owner is `git config planLock.owner`, or the current branch when that is not set.

A released lock stays, to tell the next owner where the last progress is. Locks never expire.

Exit codes:
    0  done (there may be `warn :` lines)
    1  communication or configuration failure; nothing is known to be locked
    2  wrong arguments
    3  someone holds the lock (or changed it at the same moment)

Only the standard library is used. Needs git 2.29 or later.
"""

import argparse
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote

from lint_plans import GIT_LOCATION_VARS, OVERVIEW, SKIP_FILES, default_plans_dir

OK, FAILED, HELD = 0, 1, 3
REF_ROOT = "refs/plan-locks/"
RECORD_VERSION = 1
AUTHOR = "plan-lock"
AUTHOR_EMAIL = "plan-lock@example.invalid"
TIMEOUT = 30
ID_LENGTH = 12
GUIDE = "guides/plan-lock.md"

# Characters (and dots in some places) that git does not allow in a ref name, plus `%`.
REF_UNSAFE = re.compile(r"[^\w.-]|^\.|\.(?=\.|$|lock$)")
OBJECT_ID = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
BRANCH_UNSAFE = re.compile(r"[\x00-\x20\x7f:*?\[\\^~]")


class LockError(Exception):
    """A communication or configuration failure."""

    code = FAILED


class HeldError(LockError):
    """Someone holds the lock."""

    code = HELD


def kill_tree(process):
    """Kill git and its helpers, which would keep the pipes open."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.kill()
    process.communicate()


class Git:
    def __init__(self, folder, timeout=TIMEOUT):
        self.folder = folder
        self.timeout = timeout

    def run(self, *args, stdin="", env=None):
        """(exit code, stdout, stderr); the exit code is None after a timeout."""
        environment = {k: v for k, v in os.environ.items() if k not in GIT_LOCATION_VARS}
        # Fail instead of waiting for credentials (GCM: Git Credential Manager's window).
        environment |= {"GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"} | (env or {})
        try:
            process = subprocess.Popen(
                ["git", "-C", str(self.folder), *args],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                env=environment,
                # Its own group for kill_tree; without a terminal, ssh cannot prompt either.
                start_new_session=True,
            )
        except OSError as error:
            raise LockError(f"git を実行できない: {error}") from error
        try:
            out, err = process.communicate(stdin, timeout=self.timeout)
        except subprocess.TimeoutExpired:
            kill_tree(process)
            return None, "", f"git {args[0]} が {self.timeout:g} 秒以内に終わらなかった"
        except BaseException:
            kill_tree(process)
            raise
        return process.returncode, out, err

    def output(self, *args, **kwargs):
        code, out, err = self.run(*args, **kwargs)
        if code != 0:
            raise LockError(f"git {args[0]} に失敗した: {err.strip() or f'終了コード {code}'}")
        return out

    def has_commit(self, commit):
        return self.run("cat-file", "-e", f"{commit}^{{commit}}")[0] == 0

    def is_ancestor(self, commit, other):
        return self.run("merge-base", "--is-ancestor", commit, other)[0] == 0


def encode_part(name):
    name = unicodedata.normalize("NFC", name)
    return REF_UNSAFE.sub(lambda m: "".join(f"%{b:02X}" for b in m.group().encode()), name)


def existing_folder(path):
    while not path.is_dir():
        path = path.parent
    return path


def find_plan(path):
    """(plans folder, plan name, whether the plan exists) for a plan or a file in it."""
    path = Path(path).resolve()
    for folder in (path, *path.parents):
        if (folder / OVERVIEW).is_file():
            return folder.parent, folder.name, True
    if path.name.lower() in SKIP_FILES:
        raise LockError(f"プランではない: {path}")
    if path.name == OVERVIEW:  # a deleted folder plan
        return path.parent.parent, path.parent.name, False
    if path.suffix == ".md":
        return path.parent, path.stem, path.is_file()
    if path.with_name(f"{path.name}.md").is_file():
        return path.parent, path.name, True
    return path.parent, path.name, False


def printable(text):
    return "".join(c if c.isprintable() else "?" for c in text)


def parse_record(text):
    """The record in a lock commit's message, or None when it is not one we can read."""
    try:
        record = json.loads(text)
        if record["version"] != RECORD_VERSION or record["state"] not in ("held", "released"):
            return None
        for key in ("plan", "owner", "started_at"):
            if not isinstance(record[key], str):
                return None
        for key in ("branch", "agent", "session", "commit", "released_at"):
            if not isinstance(record.get(key), str | None):
                return None
        for key in ("started_at", "released_at"):
            if record.get(key) and datetime.fromisoformat(record[key]).tzinfo is None:
                return None
    except (ValueError, KeyError, TypeError):
        return None
    # These two are passed to git.
    if record.get("commit") and not OBJECT_ID.fullmatch(record["commit"]):
        return None
    if record.get("branch") and BRANCH_UNSAFE.search(record["branch"]):
        return None
    return record


def now():
    return datetime.now(timezone.utc).replace(microsecond=0)


def elapsed(since):
    minutes = max(0, int((now() - datetime.fromisoformat(since)).total_seconds()) // 60)
    days, minutes = divmod(minutes, 24 * 60)
    hours, minutes = divmod(minutes, 60)
    if days:
        return f"{days}日{hours}時間"
    return f"{hours}時間{minutes}分" if hours else f"{minutes}分"


def describe(record, lock):
    """One line about a lock; `record` is None when it could not be read."""
    if record is None:
        return f"記録を読めない（lock {lock[:ID_LENGTH]}）"
    branch = record.get("branch") or "なし（detached HEAD）"
    commit = (record.get("commit") or "なし")[:ID_LENGTH]
    if record["state"] == "released":
        since = record.get("released_at") or record["started_at"]
        text = (
            f"解放済み: 最後の着手者 {record['owner']}、ブランチ {branch}、コミット {commit}、"
            f"解放から {elapsed(since)}"
        )
    else:
        started = datetime.fromisoformat(record["started_at"]).astimezone()
        text = (
            f"着手中: {record['owner']}、ブランチ {branch}、"
            f"エージェント {record.get('agent') or '不明'}、"
            f"{started:%Y-%m-%d %H:%M} から {elapsed(record['started_at'])}"
        )
        if record.get("session"):
            text += f"、セッション {record['session']}"
        text += f"、lock {lock[:ID_LENGTH]}"
    return printable(text)


def warn(message):
    print(f"warn : {printable(message)}")


class Locks:
    """The locks on one remote of the repository that contains `folder`."""

    def __init__(self, folder, remote="origin", timeout=TIMEOUT):
        self.git = Git(existing_folder(folder), timeout)
        self.remote = remote
        self.failure_hint = ""
        if os.environ.get("CLAUDE_CODE_REMOTE") == "true":
            self.failure_hint = (
                "\nClaude Code のクラウド環境はブランチ以外への push を拒否するので、"
                f"ロックを使えない。進め方は {GUIDE}"
            )

    def failure(self, message):
        return LockError(message + self.failure_hint)

    def ref(self, plans_dir, name):
        """The ref of a plan, and the plan's path from the top of the repository."""
        folder = self.git.folder
        prefix = self.git.output("rev-parse", "--show-prefix").rstrip("\n")
        parts = [*prefix.split("/"), *plans_dir.relative_to(folder).parts, name]
        parts = [part for part in parts if part]
        return REF_ROOT + "/".join(map(encode_part, parts)), "/".join(parts)

    def remote_refs(self, *patterns):
        code, out, err = self.git.run("ls-remote", self.remote, *patterns)
        if code != 0:
            raise self.failure(f"リモート {self.remote} を読めない: {err.strip()}")
        lines = (line.split("\t", 1) for line in out.splitlines())
        return {line[1]: line[0] for line in lines if len(line) == 2}

    def fetch(self, *refs):
        """Get the objects only: no ref and no FETCH_HEAD, which parallel sessions share."""
        return self.git.run(
            "fetch",
            "--quiet",
            "--no-tags",
            "--no-write-fetch-head",
            "--no-recurse-submodules",
            self.remote,
            *refs,
        )

    def read_record(self, lock):
        code, out, _ = self.git.run("cat-file", "commit", lock)
        return parse_record(out.partition("\n\n")[2]) if code == 0 else None

    def read(self, ref):
        """(value, record) of a lock; (None, None) when there is none."""
        for _ in range(3):
            lock = self.remote_refs(ref).get(ref)
            if lock is None:
                return None, None
            if self.git.has_commit(lock) or self.fetch(ref)[0] == 0 and self.git.has_commit(lock):
                record = self.read_record(lock)
                if record is None:
                    raise LockError(
                        f"ロックの記録を読めない（{ref}）。新しい版の plan_lock.py が書いたか、壊れている"
                    )
                return lock, record
            # It changed between ls-remote and fetch, or the fetch failed.
        raise self.failure(f"ロックの記録を取得できない（{ref}）")

    def write_record(self, record):
        """Make the lock commit. The nonce keeps equal records from having the same hash."""
        record = record | {"version": RECORD_VERSION, "nonce": secrets.token_hex(16)}
        tree = self.git.output("hash-object", "-w", "-t", "tree", "--stdin").strip()
        date = f"{int(now().timestamp())} +0000"
        env = {}
        for role in ("AUTHOR", "COMMITTER"):
            env |= {
                f"GIT_{role}_NAME": AUTHOR,
                f"GIT_{role}_EMAIL": AUTHOR_EMAIL,
                f"GIT_{role}_DATE": date,
            }
        message = json.dumps(record, indent=2) + "\n"
        return self.git.output("commit-tree", tree, "-F", "-", stdin=message, env=env).strip()

    def push(self, ref, old, new):
        """Move the lock from `old` to `new` (None: absent), or raise."""
        code, _, err = self.git.run(
            "push",
            "--quiet",
            # The hooks check the work to be pushed, and a lock has none.
            "--no-verify",
            "--no-follow-tags",
            "--no-signed",
            "--recurse-submodules=no",
            f"--force-with-lease={ref}:{old or ''}",
            self.remote,
            f"{new or ''}:{ref}",
        )
        if code == 0:
            return
        # Rejections are worded in several ways, and the response may be lost after the update.
        # So the value on the remote decides.
        reason = err.strip()
        try:
            current = self.remote_refs(ref).get(ref)
        except LockError as error:
            raise LockError(
                f"push に失敗し、結果も確かめられない。`list` で確かめる: {reason}\n{error}"
            ) from error
        if current == new:
            return
        if current != old:
            current, record = self.read(ref)
            state = describe(record, current) if current else "ロックは消えている"
            raise HeldError(f"ほかの操作と重なり、ロックが先に変わった。{state}")
        hint = self.failure_hint or (
            "\nリモートを読めるのに push だけが拒否されるときは、書き込みの権限が無いか、"
            f"ブランチ以外への push を許さない環境。進め方は {GUIDE}"
        )
        raise LockError(f"ロックを push できない: {reason}{hint}")

    def head(self):
        code, out, _ = self.git.run("rev-parse", "--verify", "--quiet", "HEAD^{commit}")
        return out.strip() if code == 0 else None

    def branch(self):
        return self.git.run("symbolic-ref", "--short", "--quiet", "HEAD")[1].strip() or None

    def owner(self):
        owner = self.git.run("config", "--get", "planLock.owner")[1].strip() or self.branch()
        if not owner:
            raise LockError(
                "着手者の名前が決まらない（detached HEAD）。"
                "`git config planLock.owner <名前>` で設定する（名前はリモートに公開される）"
            )
        return owner

    def warn_missing_progress(self, record):
        """Warn when the progress in an earlier record is not in HEAD."""
        branch, commit, head = record.get("branch"), record.get("commit"), self.head()
        where = f"ブランチ {branch or 'なし'}（着手者 {record['owner']}）"
        wanted = [commit] if commit else []
        try:
            if branch:
                ref = f"refs/heads/{branch}"
                tip = self.remote_refs(ref).get(ref)
                # While held, the recorded commit is only where the work started.
                if tip and record["state"] == "held":
                    wanted.append(tip)
                if tip and not all(map(self.git.has_commit, wanted)):
                    self.fetch(ref)
        except LockError as error:
            warn(f"前の進捗が {where} に残っていないか確かめられない: {error}")
            return
        for target in dict.fromkeys(wanted):
            if not self.git.has_commit(target):
                warn(
                    f"前の進捗 {target[:ID_LENGTH]} が手元にもリモートの {where} にも無い。"
                    "push されていないか、ブランチが消されている"
                )
                return
            if head is None or not self.git.is_ancestor(target, head):
                warn(
                    f"前の進捗 {target[:ID_LENGTH]} が今の HEAD に入っていない。{where} を確かめる"
                    "（squash・rebase でマージ済みなら問題ない）"
                )
                return

    def warn_unpushed(self, commit):
        """Warn when `commit` cannot be reached from any branch on the remote."""
        try:
            tips = set(self.remote_refs("refs/heads/*").values())
        except LockError as error:
            warn(f"最後のコミットが push 済みか確かめられない: {error}")
            return
        if commit in tips:
            return
        listed = self.git.run("cat-file", "--batch-check", stdin="".join(f"{t}\n" for t in tips))
        known = [line.split()[0] for line in listed[1].splitlines() if " commit " in line]
        revisions = "".join(f"{line}\n" for line in (commit, *(f"^{tip}" for tip in known)))
        code, out, _ = self.git.run("rev-list", "--max-count=1", "--stdin", stdin=revisions)
        if code != 0 or out.strip():
            warn(
                f"最後のコミット {commit[:ID_LENGTH]} がリモートのブランチに見つからない。"
                "push するまで、ほかの端末から見えない"
            )


def held_by_other(record, lock):
    return HeldError(f"ほかの着手者が作業している。{describe(record, lock)}")


def new_record(locks, args, plan, owner):
    agent = args.agent or ("claude-code" if os.environ.get("CLAUDECODE") else None)
    record = {
        "plan": plan,
        "state": "held",
        "owner": owner,
        "branch": locks.branch(),
        "agent": agent,
        "started_at": now().isoformat(),
        "commit": locks.head(),
    }
    return record | ({"session": args.session} if args.session else {})


def acquire(locks, args, ref, plan):
    owner = locks.owner()
    lock, before = locks.read(ref)
    record = new_record(locks, args, plan, owner)
    if before and before["state"] == "held":
        if before["owner"] != owner:
            raise held_by_other(before, lock)
        if not args.resume:
            raise HeldError(
                f"同じ着手者名で着手中。{describe(before, lock)}\n"
                "別のセッションが動いていないかユーザーに確かめ、中断した作業の再開なら --resume を付ける"
            )
        record["started_at"] = before["started_at"]
    locks.push(ref, lock, locks.write_record(record))
    print(f"着手した: {printable(plan)}（着手者 {printable(owner)}）")
    if before:
        locks.warn_missing_progress(before)


def release(locks, args, ref, plan):
    owner = locks.owner()
    lock, record = locks.read(ref)
    if lock is None:
        raise LockError(f"ロックが無い: {plan}")
    if record["state"] == "released":
        print(f"{printable(plan)}: {describe(record, lock)}")
        return
    if record["owner"] != owner:
        raise held_by_other(record, lock)
    commit = locks.head()
    record |= {
        "state": "released",
        "branch": locks.branch(),
        "commit": commit,
        "released_at": now().isoformat(),
    }
    locks.push(ref, lock, locks.write_record(record))
    print(f"解放した: {printable(plan)}")
    if commit:
        locks.warn_unpushed(commit)


def takeover(locks, args, ref, plan):
    owner = locks.owner()
    lock, before = locks.read(ref)
    if lock is None or before["state"] == "released":
        raise LockError(f"着手中ではない: {plan}。引き取らずに `acquire` を使う")
    if before["owner"] == owner:
        raise LockError(f"自分のロック: {plan}。再開なら `acquire --resume` を使う")
    if before["owner"] != args.owner or not lock.startswith(args.lock):
        raise HeldError(f"指定した相手のロックではない。{describe(before, lock)}")
    locks.push(ref, lock, locks.write_record(new_record(locks, args, plan, owner)))
    print(f"引き取った: {printable(plan)}（{printable(before['owner'])} から {printable(owner)}）")
    locks.warn_missing_progress(before)


def delete(locks, args, ref, plan):
    lock, record = locks.read(ref)
    if lock is None:
        print(f"ロックは無い: {printable(plan)}")
        return
    if record["state"] == "held" and record["owner"] != locks.owner():
        raise held_by_other(record, lock)
    locks.push(ref, lock, None)
    print(f"削除した: {printable(plan)}")
    if record["state"] == "released":
        locks.warn_missing_progress(record)


def show_list(locks):
    refs = locks.remote_refs(f"{REF_ROOT}*")
    refs = {ref: lock for ref, lock in refs.items() if ref.startswith(REF_ROOT)}
    missing = [ref for ref, lock in refs.items() if not locks.git.has_commit(lock)]
    if missing:
        locks.fetch(*missing)
    if not refs:
        print("ロックは無い")
    for ref, lock in sorted(refs.items()):
        plan = printable(unquote(ref.removeprefix(REF_ROOT)))
        print(f"{plan}: {describe(locks.read_record(lock), lock)}")


def lock_id(text):
    if not re.fullmatch(r"[0-9a-f]{7,64}", text):
        raise argparse.ArgumentTypeError("表示された lock の値（7 桁以上の 16 進数）を渡す")
    return text


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--remote", default="origin", help="ロックを置くリモート（既定: origin）")
    common.add_argument(
        "--timeout",
        type=float,
        default=TIMEOUT,
        help=f"git 1 回の制限時間の秒数（既定: {TIMEOUT}）",
    )
    plan = argparse.ArgumentParser(add_help=False)
    plan.add_argument("plan", type=Path, help="プランのフォルダかファイル（例: plans/foo）")
    who = argparse.ArgumentParser(add_help=False)
    who.add_argument("--agent", help="エージェントの名前（例: codex）。公開される")
    who.add_argument(
        "--session", help="セッション名。リポジトリを読める全員に公開されるので、要るときだけ付ける"
    )

    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("list", parents=[common], help="リポジトリの全ロックを表示する")
    command.add_argument(
        "plans_dir",
        nargs="?",
        type=Path,
        help="対象のリポジトリにあるフォルダ。省略時はこのスクリプトのあるフォルダ",
    )
    command = commands.add_parser("acquire", parents=[common, plan, who], help="着手する")
    command.add_argument(
        "--resume", action="store_true", help="同じ着手者名の、中断した作業を再開する"
    )
    commands.add_parser(
        "release", parents=[common, plan], help="解放し、最後のブランチとコミットを残す"
    )
    command = commands.add_parser(
        "takeover",
        parents=[common, plan, who],
        help="ほかの着手者のロックを引き取る（ユーザーの了承を得てから）",
    )
    command.add_argument("--from", dest="owner", required=True, help="今の着手者の名前")
    command.add_argument(
        "--lock", type=lock_id, required=True, help="確かめたときに表示された lock の値"
    )
    commands.add_parser("delete", parents=[common, plan], help="プランを終わらせるときに消す")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "list":
            folder = (args.plans_dir or default_plans_dir()).resolve()
            show_list(Locks(folder, args.remote, args.timeout))
            return OK
        plans_dir, name, exists = find_plan(args.plan)
        if args.command in ("acquire", "takeover") and not exists:
            raise LockError(f"プランが無い: {args.plan}")
        locks = Locks(plans_dir, args.remote, args.timeout)
        ref, plan = locks.ref(plans_dir, name)
        actions = {
            "acquire": acquire,
            "release": release,
            "takeover": takeover,
            "delete": delete,
        }
        actions[args.command](locks, args, ref, plan)
    except LockError as error:
        print(f"error: {error}", file=sys.stderr)
        return error.code
    return OK


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
