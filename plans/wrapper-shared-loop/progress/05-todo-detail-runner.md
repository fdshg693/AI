# Step 5 の検証記録

## 完了記録

- `todo_detail_runner.run()` を `common.loop.run_loop()` に接続した。TODO の検証、モデルとタスクの選択、`RESULT.json` の適用、出力と前進判定はワークフロー側で扱う。
- 完了数がそれまでの最大値を超えた回と、`plan` または `split` が適用された回に停滞を解除する。全完了の確認は次の回の準備時に行う。
- テストを変更せず、`uv run --locked pytest -q workflow/wrapper` は 277 件、`pnpm --filter wrapper-cline-bridge test` は 20 件通過した。
- 計画との差分なし。
