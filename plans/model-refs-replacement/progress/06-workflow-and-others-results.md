# Step 6 実行メモ（workflow・site・agent-compat・templates）

## コミット

- workflow: 7113b0e feat(playwright-app): default to gpt-6.1-terra instead of retired gpt-5.6-luna
- site: db4a337 feat(skills-site): switch suggest chat model to deepseek-v4.1-flash
- agent-compat: 0a83e99 fix(hooks): default recommend_skills to the ds-flash aim alias

アンブレラ: 3 サブモジュールのポインタ更新と本プランの更新を同じコミットで行った。

## 計画との差分・実装中の判断

- **playwright-app の単価**: `gpt-6.1-terra,1.0,5.0,0.05`。出典は https://developers.openai.com/api/docs/pricing の Flagship models（Standard、272K 入力以下の Short）。`registry/models.yaml` の `evaluated`（入力 2.0／出力 7.5）は OpenRouter 側の値で、直 API の単価とは異なる。`default` 行・`MiniMax-M3` 行は触っていない（検査対象外の大文字表記で、未知モデルのフォールバック用）。README・AGENTS.md にモデルの選び方の説明は無かったので 1 行の追記はしていない。テストは無い。
- **skills-site**: `suggest-core.js`・`tests/ai-suggest.test.mjs` に加え、`AGENTS.md`・`FEATURES.md` の説明も置き換えた。埋め込みは変更なし（索引の作り直し不要、`.github/workflows/skill-site.yml` も変更なし）。
- **agent-compat**: `recommend_skills.py` の既定と docstring を `ds-flash` にし、`just --justfile agent-compat/hooks/agent-tooling/justfile generate` で生成物を作り直した。導入済みのフックは `just hooks-update` で反映される。
- **確認だけ**: `workflow/issue-to-pr`・`workflow/claude-docker` の `config.example.toml` はエイリアスのみ。`workflow/automation/config/` に追跡されたモデル指定は無い。`templates/core` は `model: haiku` のエイリアスのみ。いずれも変更なし。

## 検証

- `just models-check --warn-only`: 指摘 0 件
- agent-tooling: `just ... test` 564 passed, 2 skipped
- skills-site: `node --test tests/ai-suggest.test.mjs` 13 pass
- 実呼び出し（OpenAI 直 API・OpenRouter）は未確認
