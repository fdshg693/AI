---
type: Plan Step
status: implementing-done
---

# Step 5: 最後の検証が失敗したら直すだけの反復を 1 回足す

## やること

`run_loop` で全タスクが done になった時点で最後の検証（`--verify`）が失敗していて、まだ `max_iterations` に余りがあれば、失敗の出力を渡して「検証を通すことだけをする」反復を 1 回足す。その後の検証の結果で終了コードを決める（通れば 0、失敗なら従来どおり警告 / `--require-verify` なら 1）。`--fix-final-verify`（`--verify` が要る）を付けたときだけ有効にする（`--require-verify` と組み合わせ可）。todo_runner と todo_detail_runner の両方に効かせる。

対象は、この起動の反復で全タスクが done になった（`finished()` が真になった）場合だけ。起動時点で全完了（`prepare` が 0 を返す）の場合は従来どおり（直さない）。

## 読むべきファイル・実行推奨Grep

**ループの終わり方を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/common/loop.py` — `run_loop` / `_iterate` の `all_done()`・`finished`・`last_failure`・`all_done_exit_code`
- 読む: `workflow/agentflow/src/agentflow/common/verify.py` — `failure_prompt` / `VerifyResult`
- 読む: `workflow/agentflow/src/agentflow/common/test_loop.py` — `--require-verify` のテスト（c64436e で追加）

**ワークフロー側の呼び出しを確認するため（優先度: 中）**

- 読む: `workflow/agentflow/src/agentflow/workflows/todo_runner/todo_runner.py` — `run_loop` に渡す `prepare`（プロンプトの組み立て、使うコンポーネント `worker`）
- 読む: `workflow/agentflow/src/agentflow/workflows/todo_detail_runner/todo_detail_runner.py` — 同（`execute` コンポーネント）
- 読む: `workflow/agentflow/src/agentflow/common/cli.py` の `add_loop_args` — `--require-verify` の引数定義
- 読む: `workflow/agentflow/src/agentflow/common/run_record.py` — 反復の記録・`stop_reason` の値

## 触るファイル

### 変更

- `workflow/agentflow/src/agentflow/common/loop.py` — 全完了・検証失敗・残り反復ありのとき、修正用の `IterationCall` で 1 回だけ回す。修正用の呼び出しはワークフローが渡すコールバック（例: `fix_call(iteration) -> IterationCall`）で作る。失敗の出力は既存どおり `_iterate` が `last_failure` としてプロンプト末尾に足すので、コールバックには渡さない（二重にしない）
- `workflow/agentflow/src/agentflow/common/test_loop.py` — 修正反復で通る / 通らない / 反復の余りが無い / 無効のとき従来どおり、のテスト
- `workflow/agentflow/src/agentflow/common/run_record.py` — 修正反復であることの記録（`call.json` か反復の記録に印を付ける）
- `workflow/agentflow/src/agentflow/runs.py` — `runs list/show` の表示（`_last_verify_failed`・`_outcome_cell`）が修正反復の後の検証を最後の検証として扱うこと
- `workflow/agentflow/src/agentflow/workflows/test_contract.py` — `--fix-final-verify` の受け入れテスト。既存の `test_require_verify_when_all_done_at_start` は変えずに通ること
- `workflow/agentflow/src/agentflow/common/cli.py` — `--fix-final-verify`（`--verify` 必須）
- `workflow/agentflow/src/agentflow/workflows/todo_runner/todo_runner.py`、`workflows/todo_detail_runner/todo_detail_runner.py`・`prompts.py` — 修正用プロンプト（「todo.json は変えず、次の検証の失敗だけを直す」）とコールバック、引数の受け渡し
- `workflow/agentflow/AGENTS.md` — `--verify` / `--require-verify` の節
- `workflow/agentflow/src/agentflow/workflows/todo_runner/AGENTS.md`・`todo_detail_runner/AGENTS.md`（`--require-verify` の記述の隣）、`common/AGENTS.md`（loop.py の説明）

## 決定事項・注意点／落とし穴

| 決定                                                                                           | 理由                                                                                                                   |
| ---------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| `--fix-final-verify` を付けたときだけ有効                                                      | 概要の「主要な決定事項」参照                                                                                           |
| 修正反復は次の反復番号（`iteration + 1`）で、通常の反復と同じく `begin_iteration` から記録する | 同じ番号にすると stop.json と call/result が同じフォルダに混ざる。番号を進めれば `max_iterations` の数え方とも一致する |
| 起動時点で全完了の場合は対象外                                                                 | その回はすでに `save_stop("all_done")` を済ませていて、記録の形がぶつかる。FB の事例（反復の中で全完了）はこれで直る   |
| 修正反復は 1 回だけで、`max_iterations` に含める                                               | FB の期待どおり。暴走させない                                                                                          |
| 修正反復では todo.json を書き込み保護にする（`protected_paths` に足す）                        | 「直すだけ」の反復でタスクの状態を変えさせない                                                                         |
| 修正反復の後は前進判定・`finished` を見ない                                                    | 全タスクは done のまま。終わり方は検証の結果だけで決まる                                                               |

- 注意: 最後の反復（`iteration == max_iterations`）で全完了すると、修正の余地は無い（従来どおりの終わり方）。FB の 3 回の run の反復数を `agentflow runs show` で確かめ、`--max-iterations` を 1 つ多めに取る案内を AGENTS.md に書くか判断する。
- 注意: `--commit` のとき、修正反復も通常の反復と同じくコミットする（トレーラで修正反復と分かるようにする）。
- 注意: 記録（`run_record`）に修正反復であることを残す（`agentflow runs show` で見分けられるように）。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` の検証の節: 修正反復の条件・回数・保護。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「loop の修正反復 + テスト」「ワークフローのプロンプトと引数」の 2 コミット。

## 実行中に判明した変更

- コミットは予定どおり 2 つ（`workflow` の `ab761d6` loop・記録・`runs show`、`615f8ec` CLI・プロンプト・文書）。agentflow は 0.2.12 に自動バンプ。
- 修正反復の印は `call.json` ではなく `result.json` の `fix_final_verify: true`（`RunRecorder.save_call(fix_final_verify=)`）。`--commit` では件名に「最後の検証の修正」、トレーラ `Fix-Final-Verify: yes`。`runs show` は OUTCOME に `（修正）`。`_last_verify_failed` は変更不要（最後に検証した回 = 修正反復を見る）。
- todo_detail_runner の修正反復は、`execute` を解決し直さず最後の反復の `IterationCall`（モデル・システムプロンプト・保護）を使い回す（タスクの model しか解決できない設定でも失敗しないため）。`RESULT.json` は呼ぶ前に消し、修正反復では `after_run` を呼ばないので適用しない。
- 修正反復のエージェントが異常終了したら `agent_failed`（1）。上限の回に全完了したときは「上限に達しているため修正の反復はしません」と出す。
- `--max-iterations` を 1 つ多めに取る案内は、FB の run を見直さずに AGENTS.md の `--verify` 節へ書いた（上限の回に全完了すると修正できないことは run を見なくても成り立つため）。
