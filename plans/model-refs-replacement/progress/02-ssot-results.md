# Step 2 実装メモ（2026-12-17）

## 変更

- `registry/models.yaml`
  - surface: `gpt-6.1-terra`・`gpt-6.2-sol` に `openai-api`、`gemini-3.8-flash`・`gemini-4-hydrogen` に `google-api`（どれも `verified_at: 2026-12-17`、根拠は Step1 の B 表）
  - 役割外: `text-embedding-3-small`（`roles: []`・`exception`・`openrouter` キーなし、`surfaces` に `openai/text-embedding-3-small`）。`verified_at` は付けていない
  - allow: `**/testdata/**` と `ids` 限定の 17 項目。`workflow/agentflow/AGENTS.md` の `ids` に `cline-pass/minimax-m3`
  - 冒頭コメントに core 名と役割外モデルの扱いを追記
- `maintenance/scripts/check/check_model_refs.py`: 旧命名 `claude-<数字>…` のパターン。テスト 2 ケース追加
- `maintenance/docs/model-selection.md`: core 一覧に `openai-api`・`google-api`、「役割の外のモデル」節、検出パターンの説明

## 検証

- `uv run pytest tests/test_check_model_refs.py tests/test_model_refresh_report.py`: 32 passed
- `just models-check --warn-only`: 退役 47 → 36 件、未登録 40 → 21 種。「古い allow」警告なし（足した allow はすべて追跡ファイルに当たる）
- 旧命名パターンで増えたのは aim2 の `claude-3-7-sonnet`（3）・`claude-3-7-sonnet-20250219`（2）だけ（仕分け表と Step4 に反映済み）。スクリプト自身のコメントに実 ID を書くと拾うので、コメントは書式だけにした

## 残り（Step3〜6 の対象）

退役 36 件: `.github`・`.pr_agent.toml`・`tool-companion-skills.md`（Step3）、my-agents・pwq/pwdo（Step4）、codex-cli-use・codex-sdk-use・claude-code-debugging・claude-settings（Step5）、playwright-app（Step6）。未登録 21 種はすべて Step1 の仕分けで「置換」のもの。
