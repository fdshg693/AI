"""キャンペーン: 候補の補充・サイクル・節目・終了・再開。"""

from __future__ import annotations

import time
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict
from pathlib import Path

from auto_refactor import candidates as cands
from auto_refactor import ledger, measure
from auto_refactor.agents import Agents, CycleFailed, Stop
from auto_refactor.checkpoint import Checkpoint, Snapshot, totals_of
from auto_refactor.config import GateConfig, Scope
from auto_refactor.cycle import Runner, as_json, copies_in, material, rules_for, section
from auto_refactor.proc import git
from auto_refactor.report import write_report
from auto_refactor.settings import Settings
from auto_refactor.state import (
    ADOPTED,
    DISCARDED,
    REVERTED,
    SKIPPED,
    Cycle,
    State,
    Store,
    write_json,
)
from auto_refactor.workspace import Workspace, fingerprint

KINDS = ("metric", "design")
MAX_SCOUTS = 2  # 1 回の候補選びで読むパッケージの数の上限
MIN_POOL_PACKAGES = (
    2  # 設計の候補を、これより少ないパッケージからは選ばない（読むものが残っている間）
)
# AI を使わない最後の検査まで進めてよい終わり方。ほかは、途中の状態のまま残して再開を待つ。
_SETTLE_ON_STOP = frozenset(
    {
        "max_cycles",
        "max_cost",
        "max_minutes",
        "no_candidates",
        "consecutive_discards",
        "auth",
        "overloaded",
        "agent_failed",
    }
)


class Campaign:
    def __init__(
        self,
        ws: Workspace,
        store: Store,
        scope: Scope,
        gate: GateConfig,
        settings: Settings,
        *,
        shared: Path = ledger.SHARED,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.time,
    ):
        self.ws, self.store, self.scope, self.gate = ws, store, scope, gate
        self.settings, self.shared, self.clock = settings, shared, clock
        self.checkpoint = Checkpoint(ws, scope, gate)
        if store.exists():
            self.state = store.load()
            self._recover()
        else:
            commits = dict(ws.commits)
            self.state = State(ws.id, commits, dict(commits), dict(commits))
        self.agents = Agents(settings, ws, store, self.state, sleep=sleep, clock=clock)
        self.runner = Runner(ws, scope, gate, self.agents, store, ws.id)

    def _recover(self) -> None:
        """強制終了したところから続けられるようにする。途中のサイクルは最初からやり直す。"""
        state = self.state
        state.stop_reason = state.stop_detail = ""
        if state.inflight is not None:
            current = state.current
            calls = state.scout_calls if state.inflight["role"] == "scout" else None
            if calls is None:
                calls = current.calls if current else state.scout_calls
            calls.append(
                {
                    **state.inflight,
                    "status": "killed",
                    "model": None,
                    "estimated": True,
                    "denied": [],
                }
            )
            state.inflight = None
        if state.current is not None:
            state.current.commits = []
        self.store.save(state)

    # --- 全体 ---
    def run(self) -> State:
        reason, detail = "error", ""
        try:
            self.ws.reset(self.state.heads)
            self.before = self._snapshot()
            self._loop()
        except Stop as stop:
            reason, detail = stop.reason, stop.detail
        except KeyboardInterrupt:
            reason, detail = "interrupted", "Ctrl+C"
        except Exception as exc:
            detail = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            self._close(reason, detail)
        return self.state

    def _close(self, reason: str, detail: str) -> None:
        state = self.state
        try:
            if reason in _SETTLE_ON_STOP:
                current = state.current
                if current is not None:
                    current.notes.append(f"途中で止めた（{reason}）。再開すると最初からやり直す")
                if state.unchecked() and not self._settle():
                    reason, detail = "checkpoint_failed", state.stop_detail
                self.ws.reset(state.heads)
                state.totals["after"] = totals_of(measure.measure(self.ws, self.gate), self.gate)
        finally:
            self.agents.tick()
            state.stop_reason, state.stop_detail = reason, detail
            self.agents.finish(reason, detail)
            self._save()
            print(f"終了: {reason} {detail}", flush=True)

    def _save(self) -> None:
        self.store.save(self.state)
        write_report(self.ws, self.store, self.state)

    def _snapshot(self) -> Snapshot:
        path = self.store.home / "baseline.json"
        if path.is_file():
            return Snapshot.load(path)
        print("変更前の全テストと全解析を流します（数分）", flush=True)
        snapshot = self.checkpoint.snapshot()
        snapshot.save(path)
        self.state.totals = {"before": snapshot.totals}
        self._save()
        return snapshot

    def _loop(self) -> None:
        state = self.state
        while True:
            if len(state.unchecked()) >= self.settings.checkpoint_every and not self._settle():
                raise Stop("checkpoint_failed", state.stop_detail)
            cycle = state.current
            if cycle is None:
                self._check_end()
                cycle = Cycle(len(state.cycles) + 1, self._next_candidate())
                state.cycles.append(cycle)
            self._save()
            self._run_cycle(cycle)

    def _check_end(self) -> None:
        state, settings = self.state, self.settings
        if len(state.finished) >= settings.max_cycles:
            raise Stop("max_cycles", f"{settings.max_cycles} サイクル")
        self.agents.check_limits()
        streak = 0
        for cycle in reversed([c for c in state.finished if c.outcome != SKIPPED]):
            if cycle.outcome not in (DISCARDED, REVERTED):
                break
            streak += 1
        if streak >= settings.max_consecutive_discards:
            raise Stop("consecutive_discards", f"{streak} 件続けて破棄")

    # --- サイクル ---
    def _run_cycle(self, cycle: Cycle) -> None:
        state = self.state
        print(f"サイクル {cycle.number}: {cycle.candidate['title']}", flush=True)
        origin = fingerprint(self.ws.origin)
        self.agents.tick()
        started = state.seconds
        self.ws.reset(state.heads)
        try:
            self.runner.run(cycle)
        except CycleFailed as exc:
            self._check_environment(str(exc))
            cycle.outcome, cycle.reason = DISCARDED, str(exc)
        if cycle.outcome == ADOPTED:
            state.heads = {**state.heads, cycle.repo: cycle.commits[-1]}
        else:
            cycle.commits = []
            self.ws.reset(state.heads)
            self._record(cycle)
        self._note_side_effects(cycle, origin)
        self.agents.tick()
        cycle.seconds = round(state.seconds - started, 1)
        write_json(self.store.cycle_dir(cycle.number) / "result.json", asdict(cycle))
        self._save()
        print(f"  → {cycle.outcome}: {cycle.reason[:200]}", flush=True)

    def _check_environment(self, failure: str) -> None:
        """採用済みの状態でも解析が動かなければ、候補のせいではない。破棄にせず、再開でやり直す。"""
        self.ws.reset(self.state.heads)
        if problems := measure.environment_problems(self.ws, self.gate):
            raise Stop(
                "environment",
                f"クローンが壊れている: {'; '.join(problems)}（起きたこと: {failure}）",
            )

    def _note_side_effects(self, cycle: Cycle, origin: dict[str, str]) -> None:
        """元のチェックアウトの変化は、人の編集かもしれないので破棄にはせず、書いて残す。"""
        now = fingerprint(self.ws.origin)
        moved = sorted(k for k in origin.keys() | now if origin.get(k) != now.get(k))
        if moved:
            cycle.notes.append(
                "サイクル中に元のチェックアウトが変わった（人の編集でなければ、テストの書き込みを疑う）: "
                + ", ".join(moved[:10])
            )
        denied = [
            f"{call['role']}: {', '.join(sorted(set(call['denied'])))}"
            for call in cycle.calls
            if call.get("denied")
        ]
        if denied:
            cycle.notes.append(f"許可していない操作を拒否した: {'; '.join(denied)}")

    def _record(self, cycle: Cycle) -> None:
        decision = ledger.decide(
            cycle.candidate,
            cycle.outcome,
            cycle.reason,
            campaign=self.state.id,
            cycle=cycle.number,
        )
        ledger.append(self.store.decisions, [decision])

    def _settle(self) -> bool:
        print("節目の検査を流します", flush=True)
        removed, failures = self.checkpoint.settle(self.state, self.before)
        for cycle in removed:
            self._record(cycle)
            write_json(self.store.cycle_dir(cycle.number) / "result.json", asdict(cycle))
            print(f"  サイクル {cycle.number} を外しました: {cycle.reason[:200]}", flush=True)
        self.state.stop_detail = "; ".join(failures.problems)[:1000]
        self._save()
        return not failures

    # --- 候補 ---
    def _next_candidate(self) -> dict:
        """指標と設計を交互に取る。片方が尽きたら、もう片方だけで続ける。"""
        self.ws.reset(self.state.heads)
        decisions = ledger.load(self.shared, self.store.decisions)
        last = self.state.cycles[-1].candidate["kind"] if self.state.cycles else "design"
        order = KINDS if last == "design" else KINDS[::-1]
        for kind in order:
            pick = self._next_metric if kind == "metric" else self._next_design
            if (candidate := pick(decisions)) is not None:
                return candidate
        raise Stop("no_candidates", "指標・設計とも、扱える候補が残っていない")

    def _used(self) -> Counter[str]:
        """パッケージごとの、扱った候補の数。"""
        return Counter(cycle.candidate["package"] for cycle in self.state.cycles)

    def _next_metric(self, decisions: list[ledger.Decision]) -> dict | None:
        measured = measure.measure(self.ws, self.gate)
        if measured.errors:
            raise Stop("error", f"解析が失敗した: {'; '.join(measured.errors)}")
        found = cands.metric_candidates(
            self.ws,
            self.scope,
            self.gate,
            measured,
            cands.revisions(self.ws),
            self.before.lines,
        )
        found = cands.spread(found, self._used())
        return next((c for c in found if not cands.is_decided(c, decisions, self.ws)), None)

    def _next_design(self, decisions: list[ledger.Decision]) -> dict | None:
        state, used = self.state, self._used()
        for scouts in range(MAX_SCOUTS + 1):
            fresh = [cands.refresh(candidate, self.ws) for candidate in state.pool]
            state.pool = [c for c in fresh if c and not cands.is_decided(c, decisions, self.ws)]
            if len({c["package"] for c in state.pool}) >= MIN_POOL_PACKAGES or scouts == MAX_SCOUTS:
                break
            package = self._next_package()
            if package is None:
                break
            self._scout(package)
        if not state.pool:
            return None
        chosen = min(range(len(state.pool)), key=lambda i: (used[state.pool[i]["package"]], i))
        return state.pool.pop(chosen)

    def _tree(self, package: str) -> str:
        repo = self.ws.repo_of(f"{package}/_")
        inner = self.ws.inner(repo, package)
        return git(self.ws.repo_dir(repo), "rev-parse", f"HEAD:{inner}").strip()

    def _next_package(self) -> str | None:
        """まだ読んでいないパッケージのうち、よく変わっているもの。"""
        allowed = [
            package
            for package in cands.packages(self.ws, self.scope)
            if self.state.scouted.get(package) != self._tree(package)
        ]
        changes = cands.revisions(self.ws)

        def key(package: str) -> tuple[bool, int, str]:
            total = sum(n for path, n in changes.items() if path.startswith(f"{package}/"))
            return package in self.state.scouted, -total, package

        return min(allowed, key=key, default=None)

    def _scout(self, package: str) -> None:
        state, repo = self.state, self.ws.repo_of(f"{package}/_")
        print(f"設計の候補を探します: {package}", flush=True)
        excluded = [p for e in self.scope.exclusions for p in e.paths]
        copies = measure.copy_ranges(measure.measure(self.ws, self.gate))
        known = [c["title"] for c in state.pool] + [
            c.candidate["title"] for c in state.cycles if c.candidate["package"] == package
        ]
        prompt = "\n".join(
            [
                section("読むパッケージ", f"`{package}/`"),
                section("対象外のパス", as_json(excluded)),
                section("意図的な複製の範囲", copies_in(copies, package)),
                section("すでに挙がった候補（挙げない）", material("known", as_json(known))),
                section("近くの規約", rules_for(self.ws, repo, [f"{package}/_"])),
            ]
        )
        try:
            found = self.agents.ask(
                "scout",
                prompt,
                state.scout_calls,
                lambda raw: cands.parse_scout(self.ws, self.scope, package, raw, copies),
            )
        except CycleFailed as exc:
            found = {"candidates": [], "bugs": [], "rejected": [{"title": "", "reason": str(exc)}]}
        state.scouted[package] = self._tree(package)
        added = cands.add_new(state.pool, found["candidates"])
        state.bugs += found["bugs"]
        name = f"{len(state.scouted):02d}-{package.replace('/', '-')}.json"
        write_json(self.store.home / "scouts" / name, found)
        self._save()
        print(f"  候補 {len(added)} 件、不具合らしいもの {len(found['bugs'])} 件", flush=True)
