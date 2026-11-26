---
type: Plan Step
status: implementing-done
---

# 03 sync と list を OS ごとの登録処理に接続する

## やること

既存の CLI 引数を維持し、`sync` と `list` が Windows タスクまたは macOS LaunchAgent を選べるようにする。macOS の dry-run と実同期で同じ操作判定を使う。

## 読むべきファイル・実行推奨Grep

- **優先度 高**。[`cli.py`](../../workflow/schedule/ai-schedule/ai_schedule/cli.py) と [`test_cli.py`](../../workflow/schedule/ai-schedule/tests/test_cli.py) で、設定の読み込み、CLI 出力、ジョブの状態と終了コードを確認する。推奨検索は `rg -n 'def sync|def list_jobs|def run|test_sync_dry_run' workflow/schedule/ai-schedule`。
- **優先度 高**。[02 の設計](02-launch-agent.md) と [Windows の登録処理](../../workflow/schedule/ai-schedule/ai_schedule/windows_task.py) で、登録状態と失敗の報告に必要な情報を確認する。

## 触るファイル

- `workflow/schedule/ai-schedule/ai_schedule/cli.py` に OS の選択、macOS の事前検証と表示を追加し、ヘルプを更新する。LaunchAgent の plist が指定する `run` の起動方法を 02 の SIGTERM 処理につなぐ。
- `workflow/schedule/ai-schedule/tests/test_cli.py` で両 OS の分岐と CLI から登録処理への接続を検証する。

## 決定事項・注意点

- OS の選択は `sync` と `list` の境界に置く。他の OS では同期と登録状態の照会に対応 OS を案内し、単発の `run` とヘルプは従来どおり使える。
- macOS の `sync` は全設定を読み込み、有効な旧形式を検出したら、対象名と `command` への移行方法を返して操作全体を止める。無効な旧形式は削除候補の判定に使う。`list` では旧形式の行も表示し、有効な場合は macOS で登録するための移行が必要と分かるようにする。
- plist が指定する内部オプション `--launch-agent` を `run` に追加し、macOS の定期実行からだけ `run_command(..., handle_sigterm=True)` を呼ぶ。ユーザー向けの `run <config> <job名>`、タイムアウト時の終了コード、先頭ハイフンを含むジョブ名の引数境界を維持する。
- macOS の dry-run と実同期は `LaunchAgents.sync(jobs, config, dry_run=...)` を呼び、返された変更の操作と対象名を表示する。`LaunchAgents.registrations()` は検証済み plist ごとに `loaded` または `unloaded` を返す。返却に含まれない設定ジョブは未登録とする。dry-run と `list` は plist、ログディレクトリ、ロックファイルを作成せず、ロード状態も変更しない。`list` は YAML 上の有効・無効と、ロード済み・未ロード・未登録を示し、設定から除かれた管理ジョブも表示する。
- macOS の登録・解除が部分失敗したら、対象ジョブ、操作、エラーを表示して失敗終了にする。事前検証・状態照会に失敗した場合は変更を始めない。GUI ドメイン不在、登録元不明、停止待ちの期限切れは未登録扱いにせず、どこで失敗したかを表示する。Windows のタスクパス、`schtasks` 呼び出し、出力と既存の終了コードは維持する。
- CLI テストには OS 選択、空の設定、旧形式が混在する設定、設定から消えたジョブ、未ロード、変更のない再同期、照会・登録失敗、dry-run の無変更、未対応 OS での `run`、LaunchAgent 経由のときだけ SIGTERM 処理が有効になることを含める。Windows の既存テストで PowerShell と新形式のアクションを継続して検証する。

## ルール更新ポイント

04 で `workflow/schedule/ai-schedule/AGENTS.md` に CLI の対応範囲と macOS の事前検証を反映する。

## 進め方

メインの実装担当が OS 選択と CLI テストを 1 TODO として進め、既存の `run` テストと Windows の登録テストを含めて確認する。

## 計画との差分

01 で必要と分かった LaunchAgent 専用の停止処理を `run` に接続し、照会・停止待ちの失敗を CLI で表示する。
