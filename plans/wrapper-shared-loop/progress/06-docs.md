# Step 6 の検証記録

## 完了記録

- `workflow/wrapper/AGENTS.md` に `run_loop()` の利用、共通処理と固有処理の配置先、`workflows/test_contract.py` で共通の振る舞いを検証する手順を追記した。
- `uv run pytest workflow/wrapper` は 277 件、`pnpm --filter wrapper-cline-bridge test` は 20 件通過した。
- ユーザーの了承を得て、実 API で 3 ワークフローを各 1 回実行した。すべて終了コード 0。`minimal_agent` は `OK` を返し、2 つの TODO ランナーは `hello.txt` に `hello` を書き、`todo.json` のタスクを `done` にした。`todo_detail_runner` は初回の計画とタスク実行を確認した。
- 計画との差分は、共通モジュール一覧と契約テストへの登録手順が Step 1〜3 で反映済みだったため、Step 6 の更新対象を詳細計画どおり `wrapper/AGENTS.md` に揃えた点のみ。
