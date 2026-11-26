---
type: Plan Step
status: implementing-done
---

# 01 共通コマンドランナーと時刻トリガー

## やること

`ai-schedule` に、設定で指定された引数列を同期実行する共通ランナーを追加する。新形式の定期ジョブでは Windows タスクが `ai-schedule run` を呼び、スケジュールの設定とコマンドの実行を分離する。

## 読むべきファイル

- [ai-schedule の設定と運用](../../workflow/schedule/ai-schedule/AGENTS.md)、`ai_schedule/config.py`、`ai_schedule/windows_task.py`、`ai_schedule/cli.py` — 既存 YAML、タスク名と同期の契約。
- [issue-agent の check.py](../../workflow/schedule/issue-agent/issue_agent/check.py) — 同期起動、タイムアウト、標準出力・標準エラーの保存と終了判定。

## 触るファイル

- `workflow/schedule/ai-schedule/ai_schedule/runner.py` と `_windows_process.py`（新規） — 引数の解決、同期実行と結果、Windows のプロセスツリー管理。
- `workflow/schedule/ai-schedule/ai_schedule/{config,cli,windows_task}.py` — 新旧設定の読み分け、実行入口、Windows タスクの登録。
- `workflow/schedule/ai-schedule/config/jobs.example.yaml` と `tests/` — 既存 PowerShell ジョブと新形式の例・回帰検証。

## 決定事項・注意点

- コマンドは運用者が設定した実行ファイルと引数の配列。トリガー情報の差し込みは引数単位で明示する。実行ファイルは固定し、シェルを介さず起動する。省略時は固定引数だけで動く。
- トリガーごとに公開する値を定義する。定期実行ではジョブ名と起動時刻を候補とし、起動時刻を予定時刻として扱わない。未知のキーや未提供の値を参照した場合は、起動前に設定エラーを返す。
- 共通ランナーは作業ディレクトリ、タイムアウト、終了コード、標準出力・標準エラーを扱う。起動失敗とタイムアウトを返せるようにし、タイムアウト時の部分出力のバイト列も保存できるようにする。ログの配置と結果の解釈は呼び出し側が決める。
- 既存の `script` / `args` と新形式を受理し、競合する指定を検出する。旧形式の PowerShell 引数とタスク登録は互換経路で維持する。新形式のタスク登録では絶対パスで入口と設定を解決し、既存の `sync`、`list`、`--dry-run`、有効・無効／削除、`\AI-Schedule\` の範囲を維持する。
- 新形式では時刻・周期とタスクの登録・削除は `sync` で反映する。コマンドは起動時の YAML を使うため、編集は次回起動から反映される。対象ジョブが無効または削除済みなら起動せず、設定ファイルの不備はエラーとして扱う。この差を移行手順に記載する。
- Windows タスクの実行ユーザーと起動ディレクトリを踏まえ、空白・日本語を含むパス、引用符、時刻設定、タイムアウトを検証する。登録コマンドと子プロセス引数はそれぞれの境界で検証し、タイムアウト後にラッパーの子プロセスが残らないことも確認する。

## ルール更新ポイント

`workflow/schedule/ai-schedule/AGENTS.md` に新旧ジョブ形式、トリガー項目、単体実行と Windows 同期の関係を追記する。

## 進め方

メインの実装担当がランナーと時刻ジョブ接続を 1 TODO として進める。既存タスク登録テストと、固定引数・任意の差し込み・終了状態のテストで確認する。

## 計画との差分

- Windows のタイムアウト処理を専用モジュールに置いた。登録コマンドと実行引数は macOS で検証し、Windows 実機での登録・起動・プロセス終了は [Step 4](04-migration.md) にまとめた。
- [Step 1 の検証記録](progress/01-command-runner.md)
