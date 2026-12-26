---
type: Plan Step
---

# Step 2: todo の処理をコアから出す

## やること

`todo.json` と `NEXT.md` の処理を `agentflow_workflows/todo/` に移す。コアには、何を反復しているかを知らない枠組みだけを残す。

## 読むべきファイル・実行推奨Grep

**todo の知識を残さないため（優先度: 高）**

- Grep: `todo|TODO_FILE|NEXT_FILE|handoff`（`workflow/agentflow/`）
- 読む: `common/loop.py`、`common/run_record.py` の再開元の判定

## 触るファイル

### 変更

- コアから移す: `common/todo.py`・`common/handoff.py` とそのテスト（`run_todo_loop` と `runs.py` は Step 1 で移した）
- コアを一般化する: `common/loop.py`・`common/run_record.py`
- 利用側: `todo_runner`・`todo_detail_runner`・`command.py`・`runs.py`

## 決定事項・注意点／落とし穴

| コアに残っている知識                        | 移し方                           |
| ------------------------------------------- | -------------------------------- |
| 修正反復で `todo.json` を書き込み禁止にする | 利用側が、保護するファイルを渡す |
| 上限で止まったときの残りタスク数の表示      | 利用側が文を渡す                 |
| コミットの件名に使う、終わったタスク名      | 利用側が件名を渡す               |
| 未完了の `todo.json` から再開元を判定する   | 利用側が、続きがあるかを渡す     |

- 利用側の `test_cli.py` は `__init__.py` のあるフォルダをすべてワークフローとみなす。`todo/` を対象から外す。
- 画面の表示・記録の形式・コミットの件名は変えない。

## 計画との差分

`workflow/` のコミットは `2b483c4`。

- `common/config.py` の「タスクの model の検証」も todo 専用だったので、`todo_detail_runner/task_model.py` へ移した
- 「続きがあるか」は真偽値でなく、表示に添える説明（`resume_note`）で渡す。表示に `todo.json` の名前が入っているため
- `command.py` は変えなかった（コアの todo を使っていない）
- コアに todo が無いことの検査は、テスト以外のコードが対象。テストが保護ファイルの例に使う `todo.json` と、各コアの確認記録は残した

## ルール更新ポイント

- todo の説明を、コアの `common/AGENTS.md`・`common/docs/` から利用側へ移す

## 作業単位

- [x] 反復と記録の一般化
- [x] todo のモジュールの移動と、コアに todo が残っていないことのテスト

## 進め方

- **実行主体**: メイン。
- 検証: 両パッケージの全テスト。手元の過去の記録で、`runs list` / `runs show` の出力が前後で一致すること。
