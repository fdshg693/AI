---
type: Rough Plan
status: promoted
---

# ai-schedule の macOS 定期実行対応

macOS でも `jobs.yaml` を使って、Windows と同じ `ai-schedule sync`、`sync --dry-run`、`list` でローカルの定期ジョブを管理したい。macOS では `ai-schedule run` でジョブを単発実行できるので、この入口を OS のスケジューラーから呼ぶ構成を検討する。既存の実行入口は [共通ランナーと時刻トリガー](../../schedule-trigger-runner/01-command-runner.md) を参照。

## 想定する互換範囲

- `daily`、`weekly`、`interval` の設定と、`sync` による作成・更新・削除、`list` による登録状態の確認を macOS にも揃える。
- 無効化・設定からの削除は同期時に反映する。`--dry-run` では作成・更新・削除の予定を表示する。同期対象は `ai-schedule` が管理するジョブに限定する。
- クロスプラットフォームで動く `command` ジョブは同じ設定を使えるようにする。Windows 固有のパスや旧形式の `script` / `args` を macOS に持ち込む場合は、必要に応じて `command` へ移す。PowerShell の移行先には `pwsh` を使う案を検討する。
- Windows 側では既存のタスク名、登録・削除、PowerShell 直接実行の回帰を確認する。

## 詳細化するときに調べること

- macOS 側は `launchd` のユーザー単位の LaunchAgent を第一候補とする。ログイン・ログアウト、スリープ復帰、タイムゾーンや夏時間、実行中に次の周期が来た場合の挙動を確認し、Windows との差を運用手順に記載する。
- `daily` と `weekly` の時刻指定、`interval` の初回起動と繰り返しをどう対応させるか決める。ジョブ名から安定した識別子を作り、設定の追加・更新・削除や途中失敗後の再同期で登録状態がどう変わるか確認する。
- 対話シェル外での Python と設定 YAML の絶対パス、実行ユーザー、作業ディレクトリ、PATH、標準出力・標準エラーの確認方法を決める。空白・日本語を含むパスと引用符付き引数も検証する。
- 詳細プランでは、CLI が OS に応じて登録先を選ぶ構成と、生成物・同期処理のテスト、macOS 実機での登録から発火・無効化・削除までの確認手順を整理する。
