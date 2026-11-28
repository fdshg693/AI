---
type: Plan Step
status: implementing-in-progress
---

# 04 運用手順を更新し、実機で確認する

## やること

macOS のセットアップ、日常運用、PowerShell ジョブの移行、失敗時の復旧を文書化する。macOS と Windows で実機確認を行い、確認済みの OS バージョンと結果を記録する。

## 実施状況

運用手順・設定例の更新と、macOS 27.2.1 の GUI ドメインでの同期・タイマー発火・稼働中の子孫終了、および Windows の自動回帰テストを実施した。[検証記録](progress/04-operation-verification.md)

専用ユーザーまたは隔離環境でログアウト・再ログインを確認する。隔離した Mac または VM でスリープ復帰とタイムゾーン切り替えを確認し、夏時間の実測可否を記録する。Windows では実機でタスクの作成・更新・削除と旧 PowerShell・新形式の起動を確認する。この両方が残っている。

## 読むべきファイル・実行推奨Grep

- **優先度 高**。[ai-schedule の README](../../workflow/schedule/ai-schedule/README.md)、[設定例](../../workflow/schedule/ai-schedule/config/jobs.example.yaml)、[ai-schedule の運用ルール](../../workflow/schedule/ai-schedule/AGENTS.md) で、インストール、既存設定、Windows 移行手順を確認する。
- **優先度 高**。[01 の調査結果](01-research-launchd.md) と [02 の同期設計](02-launch-agent.md) で、GUI セッションの制約、登録途中の失敗状態、ログの場所を確認する。
- **優先度 中**。[schedule の案内](../../workflow/schedule/AGENTS.md) と [workflow の README](../../workflow/README.md) で、登録先の記載とアンブレラでのテスト入口を確認する。推奨検索は `rg -n 'schtasks|Windows タスク|jobs.example.yaml' workflow/README.md workflow/schedule`。

## 触るファイル

- `workflow/schedule/ai-schedule/README.md` に macOS の起動条件、同期・照会、ログ、移行と復旧、両 OS の実機確認を記載する。
- `workflow/schedule/ai-schedule/config/jobs.example.yaml` で両 OS 向けの `command` 例と Windows 専用の旧形式を識別できるようにする。既存の例は無効のままにし、利用者が実行パスを設定して必要な例だけを有効にできるようにする。
- `workflow/schedule/ai-schedule/AGENTS.md`、`workflow/schedule/AGENTS.md`、`workflow/README.md` に対応 OS とスケジューラーを反映する。

## 決定事項・注意点

- アンブレラと単体 clone の起動例を示す。macOS では GUI ログイン中の対象ユーザーで同期し、Python 環境や YAML の移動後に再同期する。同じユーザーで管理したい全ジョブを含む YAML を使い、実機試験は専用ユーザーか隔離環境で行う。周期の最大値（71,582,788 分）、初回および再ロード直後の周期、スリープ中の日次・週次の復帰時のまとめ発火、スリープ・実行中の周期発火の欠落、ログアウト・電源オフ中の繰り越しなしを記載する。日次・週次は macOS のローカル時刻を使い、タイムゾーン変更時の切り替わりや夏時間で欠落・重複する時刻の実行は保証しない。
- macOS へ移す PowerShell ジョブは、別の引数として実行ファイル `pwsh`、`-NoProfile`、`-File`、スクリプトパス、既存の引数を渡す。インストール済みの `pwsh` の絶対パスを使い、Windows 固有のパスやモジュールを確認する。既存の監視など同じ処理を移行する場合は、旧環境で停止を確認してから新環境の定期実行を始める。
- macOS 実機では、dry-run で生成物や登録が変わらないことを確認し、日次・複数曜日の週次・周期ジョブを実際に発火させる。空白・日本語を含むパスと引用符を含む引数、`cwd`、標準出力・標準エラー、終了コード、長時間ジョブと次回周期を確認する。手動起動は起動経路の切り分けに使い、タイマー発火は別途記録する。
- 登録後に同じ設定で再同期し、不要な再ロードがないことを確認する。周期変更、再ログイン後の登録、スリープ復帰、未ロードからの修復、無効化、YAML からの削除を確認する。登録は対象ジョブのファイルとサービスの両方で確認し、長時間ジョブの更新・無効化・削除・GUI ログアウトで、子と同じプロセスグループの孫が残らず、再ロード後の発火が旧実行と重ならないことを確認する。再ログイン、スリープ復帰とタイムゾーン切り替えは、作業用セッションに影響しない専用ユーザーまたは隔離環境で確認する。夏時間の欠落・重複時刻の実測可否も記録する。
- 復旧手順では、ロード状態とログを確認し、Python・YAML・作業ディレクトリ・権限を点検して修正後に再同期する。`bootstrap` が I/O エラーを返した場合は GUI ドメイン、同名サービスの登録元、plist の所有者と権限、`print-disabled` の順に確認する。外部から無効化された場合は、対象ラベルと登録元を確認したうえで明示的に `enable gui/<uid>/<label>` して再同期する。手動で plist だけを消してサービスが残った場合は、対象ラベルとユーザーを照合したうえでサービスを解除する手順を案内する。
- Windows では既存のテストを実行し、実機で同じ `\AI-Schedule\<name>` の作成・更新・削除、対象外タスクの保護、旧 PowerShell の直接起動、新形式の `run` 経由の起動を確認する。利用できない環境での実機確認は未確認として記録し、完了条件に残す。

## ルール更新ポイント

- `workflow/schedule/ai-schedule/AGENTS.md` の冒頭とファイル構成を更新し、macOS の管理範囲、登録形式、永続ファイルを記載する。具体的な実行・復旧手順は README を参照する。
- `workflow/schedule/AGENTS.md` の構成表とテスト節に macOS を加え、`workflow/README.md` の自動実行の説明にも LaunchAgent 経由の経路を反映する。

## 進め方

メインの実装担当が「README と設定例」「macOS 実機」「Windows 回帰」を TODO 化し、実機確認の結果をプランの進捗記録に残す。

## 計画との差分

01 の実機で起きた外部無効化と停止待ちを復旧・検証に追加した。隔離環境を要するログアウト、復帰、タイムゾーン切り替えもここで測る。

02 で採用した周期の上限を運用手順の記載項目に追加した。

現行の GUI ドメインで plist とログの保存先を一時領域に隔離し、登録・発火・停止を検証した。作業用セッションに影響する検証と Windows 実機検証は、利用可能な隔離環境を確保できなかったため保留した。

## 残作業の引継ぎ

残りの確認項目（隔離環境での GUI ログアウト・再ログイン、スリープ復帰、タイムゾーン切り替え、夏時間の実測可否、Windows 実機でのタスクの作成・更新・削除と旧・新形式の起動）は [automation-restructure の 05](../automation-restructure/05-docs-and-cutover.md) に引き継いだ。旧構成での確認は構成変更後に意味を失うため、ここでは追加の実施をしない。本文の `workflow/schedule/` のリンクは構成変更で移動した。
