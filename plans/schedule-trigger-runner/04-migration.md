---
type: Plan Step
status: implementing-in-progress
---

# 04 既存設定の移行と運用確認

## やること

既存の設定・状態を引き継いで、従来のスケジュール、ISSUE 監視から汎用コマンド、ISSUE 監視から Docker の 3 経路を検証する。切替と復旧の手順を文書化する。

macOS での切替・復旧の再現と Docker 結合テスト、設定例と運用手順の更新は完了。Windows 実機の登録・起動と GitHub テスト用リポジトリでの PR・返信の確認は保留。

## 読むべきファイル

- [ai-schedule の設定例](../../workflow/schedule/ai-schedule/config/jobs.example.yaml)、[issue-agent の README](../../workflow/schedule/issue-agent/README.md) — 現行の登録、停止、手動実行、試行履歴とログ。
- [リポジトリ構成の規約](../../maintenance/docs/repo-layout.md) — uv workspace、単体 clone、ローカル設定の扱い。

## 触るファイル

- `workflow/README.md` と `workflow/schedule/AGENTS.md` — 構成図と入口の案内。
- `workflow/schedule/{ai-schedule,issue-agent}/README.md`、各設定例と `workflow/claude-docker/README.md` — 固定コマンド・差し込みあり・Docker 単体の例、移行・復旧手順。

## 決定事項・注意点

- 旧設定を控え、旧タスクを設定から停止して実行中の周期が終了したことを確認する。既存の DB・ログのパスとタスク名を引き継ぐ。新設定の検証、`sync --dry-run`、手動実行の順で確認し、同じ ISSUE を旧・新両方に処理させない。
- 復旧は新タスクを停止し、旧バージョンと設定を復元して再同期する。切替後に増えた試行記録も保持し、自動再実行による二重処理を避ける。ホスト直接実行へ戻す場合は旧版への明示的な切替として扱う。
- 旧 PowerShell ジョブを新形式の固定コマンドへ移す例を示す。時刻・周期を変える場合は再同期し、コマンドの編集は次回起動から反映されることを確認する。
- macOS では既存の pytest、タスク登録コマンドのテスト、固定コマンド・ISSUE 情報の差し込み、Docker 単体を検証する。Windows 実機では空白・日本語を含むパスでの登録と起動、子コマンドの引用符と終了コード、タイムアウト後の子プロセス終了を確認する。Docker 経由の PR・返信はテスト用リポジトリで確認する。

## ルール更新ポイント

`workflow/schedule/AGENTS.md` のパッケージ一覧と `workflow/README.md` の構成を更新し、各パッケージの README を運用手順の入口にする。

## 進め方

メインの実装担当が移行文書と回帰確認を 1 TODO として進める。旧設定からの切替と復旧を確認し、OS ごとの実測結果を記録する。

## 計画との差分

- Step 1 の macOS 検証を踏まえ、Windows 実機で確認する項目を具体化した。
- Windows 実機と実 GitHub での確認はユーザーの指示で見送った。実施項目は [ai-schedule](../../workflow/schedule/ai-schedule/README.md#windows-実機で確認する項目) と [issue-agent](../../workflow/schedule/issue-agent/README.md#github-テスト用リポジトリで確認する) に記載した。
- [macOS の検証記録](progress/04-migration.md)

## 残作業の引継ぎ

残りの確認項目（Windows 実機での登録・起動、テスト用リポジトリでの PR・返信の確認）は [automation-restructure の 05](../automation-restructure/05-docs-and-cutover.md) に引き継いだ。旧構成での確認は構成変更後に意味を失うため、ここでは追加の実施をしない。本文の `workflow/schedule/` のリンクは構成変更で移動した。
