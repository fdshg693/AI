# Step 4 の検証記録

## 完了記録

- `todo_runner.run()` を `common.loop.run_loop()` に接続し、モデル解決・プロンプト・各回の準備・前進判定をワークフロー側に残した。
- 前進判定は従来どおり、成功した回の完了数がそれまでの最大値を超えたときに停滞を解除する。完了判定は各回の準備時に行う。
- 既存テストをそのまま実行し、`uv run --locked pytest -q workflow/wrapper` は 277 件、`pnpm --filter wrapper-cline-bridge test` は 20 件通過した。
- 計画との差分なし。
