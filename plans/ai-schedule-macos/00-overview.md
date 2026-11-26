---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01 LaunchAgent の挙動と運用条件を確認する](01-research-launchd.md)
- [x] [02 macOS の登録・照会・削除を実装する](02-launch-agent.md)
- [x] [03 sync と list を OS ごとの登録処理に接続する](03-cli-integration.md)
- [ ] [04 運用手順を更新し、実機で確認する](04-operation-and-verification.md) — 運用手順と macOS の登録・発火・停止を確認済み。セッションを切り替える macOS の試験と Windows 実機試験が残る

# ai-schedule の macOS 定期実行対応

## 要件

- macOS のログインユーザーが、既存の `jobs.yaml` と `ai-schedule sync`、`sync --dry-run`、`list` で `daily`、`weekly`、`interval` を管理できる。
- 同期で有効ジョブを作成・更新し、無効化または YAML から削除したジョブを登録解除する。操作対象は自分のユーザーの ai-schedule 管理ジョブに限る。dry-run では同じ操作予定を表示し、OS とファイルの状態を維持する。
- macOS で登録したジョブは既存の `ai-schedule run` を使う。子コマンドの引数、`cwd`、タイムアウト、終了コードは既存の実行規則に従う。両 OS で動く `command` ジョブは同じ設定を使える。
- Windows は既存のタスク名、登録・削除、旧 `script` / `args` の PowerShell 直接実行を維持する。macOS へ移す旧ジョブは、必要に応じて `pwsh` を呼ぶ `command` に変換する。

## 実装ステップ

| 順序 | 作業                                  | 完了条件                                                                                                 |
| ---- | ------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| 01   | Apple の資料と macOS 実機で前提を確認 | 発火条件、登録状態の判定、実行中の解除時の扱いを決め、02〜04 に反映済み                                  |
| 02   | LaunchAgent の生成と登録・照会・削除  | 全周期の生成、管理範囲、部分失敗後の再同期をテストで確認済み                                             |
| 03   | `sync` および `list` の OS 切り替え   | 両 OS の CLI 経路、macOS の dry-run とエラー表示、Windows の既存経路をテストで確認済み                   |
| 04   | 運用手順と実機検証                    | macOS で登録・発火・再ログイン・無効化・削除を確認し、Windows のタスクと PowerShell の回帰結果を記録済み |

## 主要な決定事項

- macOS は GUI ログインユーザーの LaunchAgent を使う。同期対象はユーザーごとに一つのジョブ集合とし、同期にはそのユーザーで管理したい全ジョブを含む YAML を使う。別の YAML で同期すると、その設定にない管理ジョブは削除対象になる。設定ファイルを移動しても同じ名前の登録を更新できる。
- `daily` と `weekly` はローカル時刻のカレンダー指定、`interval` は登録中の経過秒数で表す。登録直後の即時起動は既定で無効とする。日次・週次はスリープ中の発火を復帰時にまとめ、周期指定はスリープ中または実行中の回を繰り越さない。ログアウトと復帰の実機確認は 04 に含める。
- macOS の停止では SIGTERM を受けたランナーが子プロセスグループを終了する。同期は登録解除後にサービスが消えるまで待ってから plist を置き換える。
- macOS の新規登録は `command` 形式を対象とする。有効な旧形式があれば、書き込み前に対象名と移行方法を表示して終了する。無効な旧形式は読み込めるため、共用設定や既存登録の削除に使える。
- 先行プランで実装済みの [共通ランナーと時刻トリガー](../schedule-trigger-runner/01-command-runner.md) を使用する。先行プランに残る GitHub 実機確認は本プランの着手条件に含めず、Windows の回帰確認は 04 に含める。

## 変更/新規ファイル一覧

- 新規 `workflow/schedule/ai-schedule/ai_schedule/macos_launch_agent.py`、`workflow/schedule/ai-schedule/tests/test_macos_launch_agent.py` を追加する。
- `workflow/schedule/ai-schedule/ai_schedule/cli.py` と `workflow/schedule/ai-schedule/tests/test_cli.py` を更新する。停止時の子プロセス処理を追加するため、`workflow/schedule/ai-schedule/ai_schedule/runner.py` と `workflow/schedule/ai-schedule/tests/test_runner.py` も更新する。
- `workflow/schedule/ai-schedule/README.md`、`workflow/schedule/ai-schedule/AGENTS.md`、`workflow/schedule/AGENTS.md`、`workflow/README.md`、`workflow/schedule/ai-schedule/config/jobs.example.yaml` を更新する。

## ルール更新ポイント

04 で `workflow/schedule/ai-schedule/AGENTS.md` に OS 別の対応形式と同期範囲を反映し、`workflow/schedule/AGENTS.md` に両 OS の登録経路を記載する。設定例と利用・復旧手順はパッケージの README に合わせる。

## 進め方

メインの実装担当が 01 → 02 → 03 → 04 の順に進める。01 の知見で後続の決定事項を更新してからコードに着手し、各ステップを 1 レビュー単位の TODO とする。

## 計画との差分

01 の実機調査で、子の終了処理と `bootout` 後の待機が必要と分かった。02・03 の変更対象に追加し、04 に隔離環境での検証項目を明記した。
