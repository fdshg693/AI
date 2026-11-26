# Step 1 共通コマンドランナーと時刻トリガー

## 完了記録

- 固定の引数列と、引数単位の `{trigger: job_name}` / `{trigger: started_at}` を実装した。時刻は実際の起動時刻を UTC で渡す。新形式は起動時に設定を読み直し、作業ディレクトリの既定を設定 YAML の所在とした。
- 共通ランナーは終了コード、標準出力・標準エラーのバイト列、起動失敗、タイムアウトを返す。プロセス終了に POSIX ではプロセスグループ、Windows では起動前に割り当てる Job Object を使う。
- 試験は macOS で `uv run --locked pytest schedule/ai-schedule schedule/issue-agent` が 89 件成功、Windows 専用 1 件スキップ。旧 PowerShell ジョブは `pwsh` を使い、新形式は Python を使って、CLI の実行入口から確認した。Ruff と差分チェックも通過した。
- 計画との差分は Windows 固有処理を専用モジュールに置いたこと。Windows タスクスケジューラ実機での登録・起動と Job Object の終了動作は Step 4 の検証項目に記載した。
