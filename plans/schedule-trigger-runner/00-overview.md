---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01 共通コマンドランナーと時刻トリガー](01-command-runner.md)
- [x] [02 GitHub ISSUE 監視の接続](02-issue-trigger.md)
- [x] [03 Claude の Docker 実行を独立](03-claude-docker.md)
- [x] [04 既存設定の移行と運用確認](04-migration.md) — Windows 実機と実 GitHub の確認は automation-restructure の 05 へ引き継ぎ、未実施のまま完了扱い

# スケジューラー・ISSUE 監視の共通化と Claude の Docker 分離

## 要件

- 定期スケジュールと GitHub ISSUE 監視をトリガーとして扱い、検知後は同じコマンドランナーで実行する。
- ジョブは固定コマンドを実行できる。必要なジョブだけ、ISSUE 番号などのトリガー情報を引数へ渡せる。
- 新しい `workflow/claude-docker/` を作り、Claude の Docker 実行を手動や他のワークフローからも呼べるようにする。
- 既存の Windows タスク、ISSUE ラベル、試行履歴、PR と ISSUE 返信の運用を引き継げるようにする。

## 実装ステップ

| 順序 | 変更                                                         | 完了条件                                                                       |
| ---- | ------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| 01   | 共通ランナーを導入し、Windows タスクから時刻ジョブを起動する | 既存の PowerShell ジョブと新形式の固定コマンドを実行できる                     |
| 02   | ISSUE の検知・認可・試行記録を共通ランナーへ接続する         | 認可済み ISSUE の情報で設定済みコマンドを実行できる                            |
| 03   | Docker ランナーを独立させ、ISSUE worker から呼ぶ             | ISSUE 監視なしの単体実行と、ISSUE から Docker 経由で結果を返す構成を検証できる |
| 04   | 設定と運用手順を更新し、切替・復旧を検証する                 | 既存の試行履歴とタスク名を引き継いで切り替えられる                             |

## 主要な決定事項

- 現行の `ai-schedule` は Windows タスクを同期し、タスクの実行時は PowerShell スクリプトを直接呼ぶ。新形式ではタスクから `ai-schedule` のジョブ実行入口を呼び、時刻トリガーの情報を組み立てる。
- `issue-agent` は従来どおり起動ごとに 1 周期を処理する。ISSUE の選定、認可、重複防止は監視側に置く。時刻と ISSUE の両方が、固定の引数列と任意のトリガー情報を同じランナーに渡す。将来は監視元を追加しても実行処理を再利用できる。
- 現行の `issue-agent` はホストの git worktree 上で Claude Agent SDK を起動している。Docker の実装は既存の `sandbox/` にある。新設する `workflow/claude-docker/` は、`issue-agent` の Claude 呼び出しと `sandbox/` の隔離設定を出発点にする。既存の `@sandbox` ポーラーの移行は別の変更とする。
- 依存の向きは `issue-agent` → `ai-schedule` のコマンドランナーと、`issue-agent` の worker → `claude-docker` の実行入口。PR 作成・確認、ISSUE 返信、試行履歴は ISSUE ワークフロー側で管理する。

## 変更/新規ファイル一覧

- `workflow/schedule/ai-schedule/` — 共通ランナー、定期ジョブの設定と実行入口、Windows タスク同期
- `workflow/schedule/issue-agent/` — ISSUE トリガー、既存設定の互換、Docker ランナーを呼ぶ worker
- `workflow/claude-docker/`（新規） — Docker イメージ、隔離設定、単体実行入口、設定例、テスト
- `workflow/README.md`、アンブレラの `pyproject.toml`、`uv.lock`、`registry/local-configs.yaml` — 構成案内、uv 依存、ローカル設定登録

## ルール更新ポイント

- `workflow/schedule/AGENTS.md` と各パッケージの `AGENTS.md` にトリガー・実行・ISSUE 固有処理の境界を記載する。
- `workflow/claude-docker/AGENTS.md` と `CLAUDE.md` を追加し、起動前提、隔離条件と検証方法を記載する。

## 進め方

メインの実装担当が 01 → 02 → 03 → 04 の順に進める。各ステップを 1 レビュー単位とし、既存入口からの回帰確認を次のステップの着手条件にする。
