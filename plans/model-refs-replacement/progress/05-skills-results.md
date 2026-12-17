# Step 5 実行メモ（skills）

## コミット

skills サブモジュール:

- a8259bd feat(ai-tools-knowledge): replace retired model IDs in delegation skills
- 7b28329 feat(cc-knowledge): update Claude and OpenAI model examples to current IDs（topics の `ccusage-docs` の docstring を含む）

アンブレラ: `skills` ポインタ更新と本プランの更新を同じコミットで行った。

## 計画との差分・実装中の判断

- **cline-cli-use**: 3 段（軽量／通常／きわめて高度）を 2 段（軽量 `cline-pass/deepseek-v4.1-flash`／通常・高度 `cline-pass/kimi-k3.1-pro`）にし、迷ったときの既定を `kimi-k3.1-pro` にした。選び方の元として `registry/models.yaml` の `cline` surface を 1 行で指した。
- **cursor-cli-use**: 表の名前列も `Grok 4.5` → `Grok 4.7` に合わせた。「性能最重要」の行の `Claude Sonnet 5 / Opus` は ID ではない説明文なので触っていない。
- **kilo-code-docs**: `extract_doc_section.py` の docstring だけの変更だが、スキル配下の変更なので `meta.version` をバンプした（writing-skill-web・ccusage-docs も同様）。
- **claude-code-openai-gateway**: `gpt-6.2-sol` は `reasoning.effort none` を拒む（models.yaml）が、コメントアウトした代替例なので注記は足していない。
- **pre-commit の索引検査**: 再生成された `CATALOG.md` が未ステージのときに加え、別プラグインの未ステージ変更（`extract_doc_section.py`）があるだけでも「unstaged or untracked index inputs」で止まった。差分を scratchpad へパッチとして退避 → コミット → `git apply` で戻した。

## 検証

- `just models-check --warn-only`: `skills/` の指摘は 0 件（残りは `workflow/playwright-app/` の Step6 分）
- pre-commit（`skill-version-bump-check`・索引検査・Prettier・secretlint）は両コミットで通過
- 実呼び出し（Cline Pass・Cursor・LiteLLM ゲートウェイ）は未確認。ID は `registry/models.yaml` の surface から引いた
