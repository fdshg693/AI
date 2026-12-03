---
type: Plan Step
status: implementing-done
---

# Step 3: `runs.py show` に done 数・最終の NEXT.md・検証の要約行を出す

## やること

- 表に DONE 列を足す。各反復の `before/` と `after/` の todo.json から新しく done になった数を数え（`common/todo.py` の `newly_done_titles`）、`+1` のように出す。2 以上の反復があれば表の下に「反復 NN で N 件まとめて done」と警告を出す。todo.json が無い・`after/` が無い反復は `-`。
- 要約の末尾に、`after/` を持つ最後の反復の `after/NEXT.md` があれば「最後の NEXT.md」として先頭 20 行ほどを出す。
- VERIFY 列を `pass (185 passed, 1 skipped)` のように出す。要約行は `verify.json` の既存の `tail`（成功なら最後のコマンド、失敗なら失敗したコマンドの末尾）の最後の空でない行から作る（記録の形式は変えない）。

## 読むべきファイル

### 優先度高

- `wrapper/runs.py` — `cmd_show` の表・`_verify_cell`・`_commit_cell`・`_cut`、`--json` の形、`show_iteration` の state 差分（`_state_diffs`）
- `wrapper/common/todo.py` — `load_todo_state`（ディレクトリを受け取る）と `newly_done_titles`
- `wrapper/common/verify.py` — `VerifyResult.to_record` の `tail` の中身
- `rg -n "state_files|TODO_FILE|NEXT_FILE" wrapper/common wrapper/runs.py` — ファイル名の定数の置き場（`NEXT_FILE` は `common/handoff.py`）

### 優先度中

- `wrapper/common/loop.py` の `_commit` — 同じ数え方をすでにしている。数え方を揃える
- `wrapper/test_runs.py` — 実行ディレクトリを手で組み立てて表を検査するテストの前例
- `wrapper/AGENTS.md` の「実行記録」節

## 触るファイル

- 変更 `wrapper/runs.py` — DONE 列・警告・最後の NEXT.md・VERIFY の要約、`--json` に `newly_done` と `final_next`
- 変更 `wrapper/test_runs.py`
- 変更 `wrapper/AGENTS.md`、`wrapper/dogfood/backlog.md`（「1 反復で done になったタスク数の検査」「最終の NEXT.md と検証の要約行」を「済」へ）

## 決定事項・注意点／落とし穴

- state ファイル名を `runs.py` に直書きしない。`meta.json` の state_files か、`common/todo.py`・`common/handoff.py` の定数を使う。
- 警告文はワークフローを問わない事実だけにする（「1 つだけの指示が守られていない」は todo_runner 固有なので書かない。todo_detail_runner はアプリが 1 件ずつ適用するので原則出ない）。
- 見出しは「最終報告」ではなく「最後の NEXT.md」にする。Step2 の後は、エージェントが最後のタスクの後に書いた引継ぎがそのまま出るだけで、最終報告として書かせてはいないため。
- 過去の all_done の実行は、最後の反復が `before/` だけの空のディレクトリ。`after/` を持つ最後の反復を探す。
- 要約行は検証の出力の一部。秘密情報の前提は Step1 と同じ。

## ルール更新ポイント

- `wrapper/AGENTS.md` の「実行記録」節: DONE 列・警告・最後の NEXT.md・VERIFY の要約

## 進め方

- メインのエージェントが直接実装する。Step2 のコミットの後に 1 TODO・1 コミット。

## 実行中に判明した変更

- VERIFY の要約は前後の `=` を除き、幅 48 字で切る（pytest の `343 passed, 3 skipped, 2 deselected in 9.12s` が収まる幅）。「最後の NEXT.md」は 20 行を超えたら残りの行数と `--json` の案内を出す。過去の実行 af0b（反復 01 で +3）・0acd（反復 02 で +2）で警告が出ることを確認した
