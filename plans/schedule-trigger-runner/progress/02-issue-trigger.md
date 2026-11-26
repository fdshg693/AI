# Step 2 GitHub ISSUE 監視の接続

## 完了記録

- 認可済みの対応ラベルに対し、`[execution].command` または既定の worktree worker を共通ランナーで同期実行する。対応外ラベルへの通知も認可後に行い、コマンドの終了コード・起動失敗・タイムアウトを既存 SQLite の試行結果とログに保存する。
- macOS の `uv run --locked pytest schedule/ai-schedule schedule/issue-agent` は 108 件成功、Windows 専用 1 件スキップ。同じ ISSUE を並行の 2 周期で処理し、実コマンドの起動が 1 回になることを確認した。未認可、処理上限、起動失敗、タイムアウトの部分出力も確認した。
- アンブレラでは隔離環境で両パッケージを解決し、`uv run ai-schedule` を確認した。単体 clone 相当の一時ディレクトリでは `uv run --project`、`pwsh` 経由の `scripts/check.ps1`、試行履歴の表示とリセット、既定 worker の起動を確認した。GitHub の応答にはスタブを使った。
- 計画との差分は、パス依存のためにアンブレラの `pyproject.toml` も更新したことと、認可用 GitHub API のページングを加えたこと。Windows 実機と稼働中の GitHub リポジトリでの運用確認は Step 4 で扱う。
