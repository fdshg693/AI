"""``auto-refactor`` コマンド。AI は呼ばない（クローンの管理と、機械判定だけ）。"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path

from auto_refactor import measure, testing
from auto_refactor.config import (
    PROJECT_DIR,
    ConfigError,
    Spec,
    load_gate,
    load_scope,
    plan_warnings,
)
from auto_refactor.gate import Gate, GateResult
from auto_refactor.proc import ProcError
from auto_refactor.workspace import (
    DEFAULT_HOME,
    Workspace,
    WorkspaceError,
    create,
    not_included,
    open_workspace,
    remove,
    resolve_home,
)

UMBRELLA_ROOT = PROJECT_DIR.parents[1]


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="auto-refactor", description=__doc__)
    parser.add_argument("--home", type=Path, default=DEFAULT_HOME, help="作業用クローンの置き場")
    commands = parser.add_subparsers(dest="command", required=True)

    new = commands.add_parser("create", help="作業用クローンを作り、依存を入れる")
    new.add_argument("id")
    new.add_argument("--origin", type=Path, default=UMBRELLA_ROOT, help="クローン元")
    commands.add_parser("list", help="作業用クローンの一覧")
    for name, text in (
        ("reset", "各リポジトリの HEAD へ戻し、未追跡のファイルを消す"),
        ("remove", "作業用クローンを消す"),
    ):
        commands.add_parser(name, help=text).add_argument("id")

    test = commands.add_parser("test", help="クローンの中でテストを流す")
    test.add_argument("id")
    test.add_argument("groups", nargs="*", help="グループ名（省くと全部）")

    measured = commands.add_parser("measure", help="クローンの静的解析を流す")
    measured.add_argument("id")

    gate = commands.add_parser("gate", help="差分を判定する（不合格なら終了コード 1）")
    gate.add_argument("id")
    gate.add_argument("--spec", type=Path, required=True, help="仕様の JSON")
    gate.add_argument("--base", default="HEAD", help="変更前のコミット（既定 HEAD）")
    gate.add_argument("--commit", help="作業ツリーの代わりに、このコミットを親と比べる（監査）")
    gate.add_argument("--keep-going", action="store_true", help="不合格でも残りの検査を続ける")
    gate.add_argument("--out", type=Path, help="全結果の JSON の出力先")
    return parser


def _create(args: argparse.Namespace) -> int:
    for note in not_included(args.origin.resolve()):
        print(f"入らないもの: {note}", file=sys.stderr)
    for warning in plan_warnings(load_scope(), args.origin / "plans"):
        print(f"警告: {warning}", file=sys.stderr)
    ws = create(args.origin, args.id, base=args.home)
    print(ws.root)
    return 0


def _list(home: Path) -> int:
    for path in sorted(home.expanduser().glob("*/workspace.json")):
        try:
            ws = open_workspace(path.parent)
        except (WorkspaceError, ProcError) as exc:
            print(f"{path.parent.name}: {exc}", file=sys.stderr)
            continue
        dirty = sum(len(ws.dirty(repo)) for repo in ws.repos())
        print(f"{ws.id}\t{ws.commits['.'][:9]}\t変更 {dirty} 件\t{ws.root}")
    return 0


def _test(ws: Workspace, names: list[str]) -> int:
    config = load_gate()
    groups = testing.load_groups(ws, load_scope())
    if unknown := set(names) - {group.name for group in groups}:
        raise ConfigError(f"知らないグループ: {', '.join(sorted(unknown))}")
    chosen = [group for group in groups if not names or group.name in names]
    results = testing.run_groups(ws, chosen, timeout=config.test_timeout_seconds, jobs=config.jobs)
    failed = False
    for result in sorted(results.values(), key=lambda r: -r.seconds):
        ok = result.exit in testing.OK_EXITS
        failed |= not ok
        status = "ok" if ok else f"失敗（終了 {result.exit}）"
        print(f"{result.seconds:6.1f}s {status} {result.group}: {len(result.outcomes)} 件")
        if not ok:
            print("\n".join(f"    {test}" for test in sorted(result.failed())) or result.log)
    return int(failed)


def _measure(ws: Workspace) -> int:
    result = measure.measure(ws, load_gate())
    for error in result.errors:
        print(error, file=sys.stderr)
    print(f"指摘 {len(result.findings)} 件、関数 {len(result.functions)} 個")
    return int(bool(result.errors))


def _print(result: GateResult) -> None:
    for check in result.checks:
        print(f"{'合格' if check.passed else '不合格'} {check.name}（{check.seconds} 秒）")
        for problem in check.problems:
            print(f"  - {problem}")
        for note in check.review:
            print(f"  レビューで見る: {note}")
    if result.skipped:
        print(f"未実施: {', '.join(result.skipped)}")
    print("判定: " + ("合格" if result.passed else "不合格"))


def _gate(ws: Workspace, args: argparse.Namespace) -> int:
    spec = Spec.from_dict(json.loads(args.spec.read_text(encoding="utf-8")))
    base = args.base
    context: contextlib.AbstractContextManager = contextlib.nullcontext()
    if args.commit:
        if ws.dirty(spec.repo):
            raise WorkspaceError("コミットを監査する前に、作業ツリーをきれいにしてください")
        commit = ws.rev(spec.repo, args.commit)
        base, context = f"{commit}^", ws.at_tree(spec.repo, commit)
    with context:
        result = Gate(ws, spec, load_scope(), load_gate(), base=base).run(
            keep_going=args.keep_going
        )
    if args.out:
        text = json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n"
        args.out.write_text(text, encoding="utf-8")
    _print(result)
    return 0 if result.passed else 1


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        if args.command == "create":
            return _create(args)
        if args.command == "list":
            return _list(args.home)
        home = resolve_home(args.id, args.home)
        if args.command == "remove":
            remove(home)
            return 0
        ws = open_workspace(home)
        if args.command == "reset":
            ws.reset()
            return 0
        if args.command == "test":
            return _test(ws, args.groups)
        if args.command == "measure":
            return _measure(ws)
        return _gate(ws, args)
    except (ConfigError, WorkspaceError, ProcError, OSError, json.JSONDecodeError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
