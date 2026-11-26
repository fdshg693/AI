# Step 2 の検証記録

## 完了記録

- 両ワークフローで一致していた 4 関数を `common/todo.py` と `common/handoff.py` に移し、ファイル名定数を共通化した。既存テストの import を維持した。
- 単体テストを 11 件追加した。既存テストの変更なしで `uv run --locked pytest -q workflow/wrapper` は 263 件、`pnpm --filter wrapper-cline-bridge test` は 20 件通過した。
- 計画との差分は `todo_detail_runner.py` の import 元を共通層へ切り替えたこと。既存の `todo_state.load_todo_state` は再公開した。
