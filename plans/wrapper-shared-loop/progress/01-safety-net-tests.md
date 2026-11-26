# Step 1 の検証記録

## 完了記録

- 2 つの TODO ワークフローに標準出力の全文一致テストを 9 件追加した。作業ディレクトリとその `todo.json` の絶対パスを置換し、最終反復で全タスクを完了した場合の上限終了も固定した。
- 3 ワークフローの `run()` に対する共通テスト 15 件を追加し、ワークフロー追加時の登録手順を `workflows/AGENTS.md` に追記した。
- `uv run --locked pytest -q workflow/wrapper` は 252 件、`pnpm --filter wrapper-cline-bridge test` は 20 件通過した。共通テストと出力比較テストの単独実行も通過した。
- 計画との差分なし。
