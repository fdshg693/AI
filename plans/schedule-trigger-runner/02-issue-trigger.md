---
type: Plan Step
status: implementing-done
---

# 02 GitHub ISSUE 監視の接続

## やること

`issue_agent.check` の検知・認可・試行記録を保持し、固定だった worker 起動を共通ランナーへの呼び出しに置き換える。設定で任意の登録済みコマンドを選べるようにし、従来の worker を互換用の既定コマンドにする。

## 読むべきファイル

- [check.py](../../workflow/schedule/issue-agent/issue_agent/check.py)、`github_ops.py`、`config.py` — ラベル検索、付与者の認可、上限、設定の解決方法。
- [attempt_store.py](../../workflow/schedule/issue-agent/issue_agent/attempt_store.py)、`scripts/check.ps1` — 起動前の原子的な試行記録、手動リセット、手動・定期起動の経路。
- [01 共通コマンドランナー](01-command-runner.md) — コマンドと実行結果の契約。

## 触るファイル

- `workflow/schedule/issue-agent/issue_agent/{check,config}.py` と `config.example.toml` — 1 周期の監視、起動先の設定、既存 worker 向けの既定値。
- `workflow/schedule/issue-agent/issue_agent/{github_ops,attempt_store}.py` — ラベル付与者の全ページ照合と、監視設定での試行記録 CLI。
- `workflow/schedule/issue-agent/pyproject.toml` とアンブレラの `pyproject.toml`・`uv.lock` — 共通ランナーへのパス依存。アンブレラと単体 clone の両方で解決する。
- `workflow/schedule/issue-agent/tests/` — コマンド選択・認可・重複・タイムアウト・起動失敗の回帰確認。

## 決定事項・注意点

- `config.toml` の `[execution].command` に固定の引数列を指定する。差し込みは設定済みのリポジトリ識別子（`repository`）と検証済みの ISSUE 番号（`issue_number`）。ラベルは認可と対応可否の判定に使う。ISSUE 本文・コメントが必要な処理は、番号を受け取った worker が取得する。
- 監視の設定と既定 worker の設定を分けて検証する。汎用コマンドの起動にはリポジトリと監視に必要な設定を使い、Claude のモデル・上限・API 認証は既定 worker の実行時に検証する。
- ラベル付与者の認可、未対応ラベルの通知と試行記録、1 周期の処理上限を回帰確認する。未対応ラベルへの書き込みにも認可を適用し、未認可の候補は実行・通知・試行記録の対象から外す。
- 既存 SQLite の DB パス・スキーマ・試行履歴を再利用する。複数周期が重なっても起動前の原子的な試行記録を獲得した処理だけが実行する。起動失敗・タイムアウトも結果とログを保存し、再試行は既存の手動リセットで扱う。監視設定の対象リポジトリを変える場合は DB も分ける。
- `scripts/check.ps1`、`python -m issue_agent.check`、`attempt_store --show/--reset` を互換入口として残す。監視は子プロセスの終了を待ってから次の候補に進む。汎用コマンドの終了を PR 成功とみなす処理は持たせない。

## ルール更新ポイント

`workflow/schedule/AGENTS.md` と `workflow/schedule/issue-agent/AGENTS.md` に、監視側が所有する認可・試行記録と、設定から選ぶ実行先の契約を記載する。

## 進め方

メインの実装担当が 01 の完了後に進める。テスト用コマンドで、同じ ISSUE を並行に検知しても起動が 1 回に限られ、未認可では起動されないことを確認する。

## 計画との差分

- 両方の配置で同じ依存定義を使うため、アンブレラでは `ai-schedule` を `issue-agent` のパス依存として取り込む。アンブレラ直下の `uv run ai-schedule` と単体 clone の `uv run --project` を検証した。
- 最後の付与イベントを取得するため GitHub API をページングし、監視で取得する ISSUE 一覧を番号のみにした。 [Step 2 の検証記録](progress/02-issue-trigger.md)
