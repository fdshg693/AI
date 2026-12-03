---
type: Plan Step
status: implementing-done
---

# Step 2: 反復の後に全完了を判定し、prepare で止まった理由を記録する

## やること

- `run_loop` に省略可の完了判定（例: `finished: Callable[[], bool] | None`）を足し、成功した反復の**コミットの後・停滞判定の前**に呼ぶ。真なら完了の行を出して `0, "all_done"` で終える。todo_runner / todo_detail_runner は `is_all_done(load_todo_state(workdir))` を渡す。これで上限の回に最後のタスクを終えても `max_iterations`・exit 1 にならず、全完了を確かめるだけの空の反復ディレクトリも作られなくなる。
- prepare が int を返して止めた回（起動時点で全完了、todo_detail_runner の 1 を返す経路）は、`RunRecorder` に `stop.json`（`{"reason": "all_done" | "prepare_stopped"}`）を書かせる。`read_iterations` で読み、`runs.py show` の OUTCOME 列は `none` ではなく `stop: all_done` と出す。`--iteration N` の説明文も同じ理由を出す。

## 読むべきファイル

### 優先度高（ループと記録の今の形）

- `wrapper/common/loop.py` — `_iterate`（prepare の int 判定、成功時の順序、`max_iterations` で抜ける末尾）と `run_loop` の docstring（1 回の順序）
- `wrapper/common/run_record.py` — 冒頭の docstring のファイル一覧、`begin_iteration`・`save_*`・`IterationRecord`・`read_iterations`、ファイル名の定数群
- `wrapper/runs.py` — `cmd_show` の行の組み立て（L196〜210）と `show_iteration` の「prepare で止まったか、コアが例外を投げた回」の文
- 両ワークフローの `prepare` の「全タスクが完了しました（N タスク）。」の出力（`todo_runner.py:187`、`todo_detail_runner.py:133`）

### 優先度中（今の挙動を固定しているテスト）

- `wrapper/workflows/todo_runner/test_output.py`・`todo_detail_runner/test_output.py` の `test_iteration_limit_output`（上限の回の全完了 → exit 1 を確かめている）と `test_completion_output`（完了の行を完全一致で比べている）
- `wrapper/workflows/todo_runner/test_todo_runner.py:159` 付近（空の `iterations/03/before` があることを確かめている）
- `wrapper/common/test_loop.py`・`test_run_record.py`・`wrapper/test_runs.py` — fake core で反復を回すテストの組み方
- `wrapper/AGENTS.md` の「実行記録」節（L57〜113）

## 触るファイル

- 変更 `wrapper/common/loop.py` — 完了判定の引数・docstring の順序
- 変更 `wrapper/common/run_record.py` — `STOP_FILE`・`save_stop`・`IterationRecord.stop`・docstring
- 変更 `wrapper/runs.py` — OUTCOME 列と `--iteration` の文、`--json` に `stop`
- 変更 `wrapper/workflows/todo_runner/todo_runner.py`・`todo_detail_runner/todo_detail_runner.py` — 完了判定を渡す。完了の行を出す関数を prepare と完了判定で共有する
- 変更 テスト: `test_loop.py`（上限の回に全完了 → exit 0・all_done）、`test_run_record.py`（stop.json）、`test_runs.py`（表の `stop:`）、`test_output.py` ×2（`test_iteration_limit_output` は未完了のタスクを残す台本に書き換え、上限の回に全完了する場合のテストを別に足す）、`test_todo_runner.py`（空の反復ディレクトリを期待しない）
- 変更 `wrapper/AGENTS.md`、`wrapper/dogfood/backlog.md`（「prepare で止まった理由」「全完了を検出するのが次の反復の prepare」を「済」へ）

## 決定事項・注意点／落とし穴

- 完了の行「全タスクが完了しました（N タスク）。」は反復後の判定でも同じ文で出す（出力の互換を保ち、`test_completion_output` は文を変えずに済ませる。行の前後の改行の差は実装時に合わせる）。
- 判定はコミットの後に置く（前だとその回の差分がコミットされない）。停滞判定より前に置く（タスクを減らして全部 done にした回などで `stagnant` に先に当たらないように）。
- 検証が失敗した回でも全完了なら `all_done` で終わる。今も次の prepare で同じく all_done になるので振る舞いは悪化しない。findings で「検証失敗のまま exit 0」が見えたら backlog の「検証の失敗の扱い」に回す。
- 過去の記録には `stop.json` が無い。`runs.py` は無いときに今の `none` 表示を残す（後方互換）。
- この変更の後、todo_runner で `stop.json` が書かれるのは起動時点で全完了している場合だけになる。
- `run_loop` の呼び出し元は todo_runner・todo_detail_runner・`test_loop.py` だけ（minimal_agent は使っていない）。引数は省略可で足す。`StopReason` の値は増やさない。

## ルール更新ポイント

- `wrapper/AGENTS.md` の「実行記録」節: ファイル表に `stop.json`、「OUTCOME が `none` の回」の説明を `stop:` 表示に合わせて直す。`run_loop` と `run_record.py` の docstring も同時に直す

## 進め方

- メインのエージェントが直接実装する。1 TODO・1 コミット（ループの変更と記録の変更は同じ「終わり方」の話なので分けない）。アンブレラのルートで `uv run pytest workflow/wrapper`。

## 実行中に判明した変更

- 完了の行を出す関数は各ワークフローの `finished()`（全完了なら行を出して真）にし、`prepare` の起動時点の判定と `run_loop(finished=)` の両方で使った。`finished` はエージェントが異常終了した回には呼ばない（異常終了の判定の後に置いた）。計画どおりで `test_completion_output` は変更なし
