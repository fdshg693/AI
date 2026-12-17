# Step 1 調査結果（2026-12-17）

`just models-check --warn-only`（退役 47 件・未登録 40 種、計 190 出現）を出現ごとに仕分けた記録。結論と後続ステップへの反映先は [01-research-classification.md](../01-research-classification.md) の「調査結果」。

## A. 仕分け表

判定: **置換**（→置き換え先）／**allow**（Step2 で `registry/models.yaml` に足す）／**SSOT**（Step2 で `models.yaml` に足す）／**対象外**（誤検出など）。「R」は退役、「U」は未登録。

### アンブレラ

| 出現                                                 | ID                                 | 文脈                     | 判定                                                           |
| ---------------------------------------------------- | ---------------------------------- | ------------------------ | -------------------------------------------------------------- |
| `.github/workflows/claude-issue-triage.yml:43`       | claude-sonnet-5 (R)                | 既定（直 API）           | 置換 → `claude-sonnet-5-5`（Step3）                            |
| `.github/workflows/gaw-issue-triage.md:7`            | gpt-5.6-luna (R)                   | 既定（codex エンジン）   | 置換 → `gpt-6.1-terra`（Step3、lock 再コンパイル）             |
| `.pr_agent.toml:6`                                   | gpt-5.6-luna (R)                   | 既定                     | 置換 → `gpt-6.1-terra`、`fallback_models = []` を明示（Step3） |
| `.github/workflows/skill-site.yml:97`                | openai/text-embedding-3-small (U)  | コメント                 | SSOT（埋め込み）。変更なし                                     |
| `docs/topics/browser-automation/delegation.md:52,54` | deepseek-v4-flash-0731, gpt-5-nano | 評価結果の記録           | allow（`ids` 限定）                                            |
| `docs/topics/browser-automation/site-recon.md:25`    | google/gemini-2.5-flash-lite (U)   | pwq 既定の説明           | 置換（Step3、Step4 の pwq と同じ回）                           |
| `maintenance/docs/aim-automation.md:16,29`           | gpt-120b ほか aim 略記             | aim の段階の説明         | 置換（Step3、Step4 の aim 略記に揃える）                       |
| `maintenance/docs/tool-companion-skills.md:18`       | gpt-5.6-luna (R)                   | aim のエスカレーション例 | 置換（同上）                                                   |
| `maintenance/docs/model-selection.md:77,88`          | o4-mini, claude-opus-4-8           | 検査の説明自身の例       | allow（`ids` 限定）                                            |

### skills

| 出現                                                                                            | ID                                                                 | 文脈                                             | 判定                                                                                               |
| ----------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ------------------------------------------------ | -------------------------------------------------------------------------------------------------- |
| `ai-tools-knowledge/.../codex-cli-use/SKILL.md`（8 行＋frontmatter）                            | gpt-5.6-luna (R), gpt-5.6-sol                                      | 既定・例                                         | 置換 → `gpt-6.1-terra`／`gpt-6.2-sol`（Step5）。`CATALOG.md:365` は生成物で追従                    |
| `codex-sdk-use/SKILL.md:279,280`                                                                | gpt-5.6-luna (R), gpt-5.6-sol                                      | 選択表                                           | 置換（同上）                                                                                       |
| `codex-sdk-use/SKILL.md:179,198,253,282`                                                        | gpt-5.4                                                            | 公式サンプルの抜粋（282 行で「使わない」と明記） | allow（`ids` 限定）                                                                                |
| `cline-cli-use/SKILL.md`（40〜94 行）                                                           | cline-pass/glm-5.2・minimax-m3・kimi-k3                            | 推奨の呼び方・段階表                             | 置換 → `cline-pass/deepseek-v4.1-flash`（軽量）／`cline-pass/kimi-k3.1-pro`（通常・高度）（Step5） |
| `cline-plugin-writer/plugin-reference.md:241`、`cline-sdk-docs/sdk-reference.md:50,156,209`     | claude-sonnet-4-6                                                  | 上流 SDK の例                                    | allow（`ids` 限定）                                                                                |
| `kilo-agent-writer/modes.md:21,101,164`、`subagents.md:36,71,231`                               | anthropic/claude-sonnet-4-20250514 ほか                            | kilo.ai ドキュメントの例                         | allow（`ids` 限定）                                                                                |
| `cursor-cli-use/README.md:37,41`                                                                | grok-4.5-*, claude-sonnet-5-high                                   | 日付付きの実機確認表                             | allow（`ids` 限定）                                                                                |
| `cursor-cli-use/eval-logs/README.md:17`                                                         | grok-4.5                                                           | ログ書式の例                                     | allow（`ids` 限定）                                                                                |
| `cursor-cli-use/memos/*.md`                                                                     | gpt-5, claude-opus-4-8(-fast)                                      | Cursor ドキュメントの引用（日付付き）            | allow（`ids` 限定）                                                                                |
| `cursor-cli-use/SKILL.md:56`                                                                    | grok-4.5-xhigh                                                     | 段階表（既定）                                   | 置換 → `grok-4.7-medium`（Step5）                                                                  |
| `vscode-copilot-docs/generate_copilot_excerpt.py`・`verify_agent_relevance.py`                  | gpt-120b ほか aim 略記                                             | argparse の `choices`・既定                      | 置換（Step5、Step4 の aim 略記に揃える）                                                           |
| `cc-knowledge/.../claude-code-debugging/hooks-logging.md:291`、`logs-and-settings.md:46`        | claude-haiku-4-5-20251001 (R)                                      | 実地検証のコマンドの記録                         | allow（`ids` 限定）                                                                                |
| `claude-code-debugging/otel-reference.md:149`                                                   | claude-haiku-4-5 (R)                                               | 観測したテレメトリの記録                         | allow（`ids` 限定）                                                                                |
| `claude-code-debugging/logs-and-settings.md:148,149,152`、`claude-settings/settings.md:101,102` | claude-sonnet-5, claude-haiku-4-5 (R)                              | 設定キー表の「例」列                             | 置換 → `claude-sonnet-5-5`／`claude-haiku-5-5`（Step5）                                            |
| `writing-hooks/hooks.md:142`                                                                    | claude-opus-5                                                      | 汎用の例（「など」）                             | 置換 → `claude-opus-5-5`（Step5）                                                                  |
| `claude-code-openai-gateway/`（README・config.yaml・setup.md・smoke-test）                      | gpt-5-mini（19）, gpt-4o                                           | 同梱の LiteLLM 設定の既定・例                    | 置換 → `gpt-6.1-terra`（既定）／`gpt-6.2-sol`（コメントの代替）（Step5）                           |
| `topics/.../openrouter-docs/references/*.md`                                                    | google/gemini-2.5-pro-preview, openai/gpt-4o, gpt-4-turbo, gpt-5.2 | 上流ドキュメントの例                             | allow（`ids` 限定）                                                                                |

aim 略記のついでに見つかったもの（検査では拾えない）: `kilo-code-docs`・`writing-skill-web`・`ccusage-docs` の `extract_doc_section.py` の docstring にある `--model glm-5.2` → Step5 で aim の新しい略記に揃える。

### tools

| 出現                                                                  | ID                                                                                                           | 文脈                                     | 判定                                                           |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ | ---------------------------------------- | -------------------------------------------------------------- |
| my-agents（`agents/*.yaml`・`cli.py:161`・`AGENTS.md`・SKILL.md）     | gpt-5.6-luna (R), gpt-5.6-terra                                                                              | 既定・例                                 | 置換 → `gpt-6.1-terra`（例の 2 つ目は `gpt-6.2-sol`）（Step4） |
| pwq/pwdo `models.json.example`・README                                | gemini-2.5-flash(-lite), glm-5.3-flash, gpt-5-nano, gpt-5-mini                                               | example の alias                         | 置換（下の C-1。Step4）                                        |
| `pwdo/README.md:346,445`                                              | deepseek/deepseek-v4-flash-0731                                                                              | 実行時のコスト出力の記録                 | allow（`ids` 限定）                                            |
| aim（`models.json.example`・README・`aim_cli.py`・`docs/library.md`） | z-ai/glm-5.3-flash、略記、gpt-oss-120b:free、minimax-m3                                                      | 既定・例                                 | 置換（下の A-1。Step4）                                        |
| aim2（`models.json.example`・README・`src/cli.ts`）                   | glm-5.3-flash, gemini-2.5-flash, gpt-4o(-mini), claude-3-7-sonnet(-20250219)（Step2 の旧命名パターンで検出） | example・ヘルプ                          | 置換（下の C-2。Step4）                                        |
| `openrouter/README.md:50`                                             | gpt-6                                                                                                        | `--id` の部分一致フィルタ（ID ではない） | allow（`ids` 限定）                                            |
| `imagegen/imagegen_core/models.py:173,186`、`README.md:301`           | gemini-3.1-flash-image ほか                                                                                  | 画像生成モデルの組み込み表               | allow（`ids` 限定。役割外）                                    |
| `skill-tools/skill_tools/index/embedding.py:18`                       | openai/text-embedding-3-small                                                                                | 既定                                     | SSOT（埋め込み）。変更なし                                     |

### workflow・site・agent-compat

| 出現                                                                           | ID                            | 文脈                           | 判定                                                                                   |
| ------------------------------------------------------------------------------ | ----------------------------- | ------------------------------ | -------------------------------------------------------------------------------------- |
| `workflow/agentflow/.../copilot_cli/testdata/*.jsonl`                          | claude-haiku-4.5 (R)          | 実出力の記録                   | allow（`**/testdata/**`）                                                              |
| `workflow/agentflow/AGENTS.md:282`                                             | cline-pass/minimax-m3         | 日付付きの記録                 | allow（既存項目の `ids` に足す）                                                       |
| `workflow/playwright-app/`（`.env.example`・`config.py`・`model_pricing.csv`） | gpt-5.6-luna (R)              | 既定・単価表                   | 置換 → `gpt-6.1-terra`（Step6）                                                        |
| `site/skills-site/`（`embeddings.js` ほか説明）                                | openai/text-embedding-3-small | 既定                           | SSOT（埋め込み）。変更なし                                                             |
| `site/skills-site/api/src/lib/suggest-core.js:1` ほか説明                      | minimax/minimax-m3            | 既定（レコメンドのチャット）   | 置換 → `deepseek/deepseek-v4.1-flash-1214`（Step6。`tests/ai-suggest.test.mjs:91` も） |
| `agent-compat/.../adapters/claude/recommend_skills.py:52,89`（と generated）   | `mini-m3`（aim 略記）         | コードの既定（検査で拾えない） | 置換 → aim の新しい既定略記（Step6。今の example に無い略記なので壊れている）          |

## A-1. aim の略記

- 追跡されている `tools/llm/aim/models.json.example` は `glm-5.3-flash`（`z-ai/glm-5.3-flash`、既定）と `gemini-3.8-flash` だけ。`mini-m3`・`gpt-120b`・`glm-5.2`・`gpt-luna` はどこにも定義が無く、ドキュメント・スキル・スクリプト・agent-compat のコード既定がすべて古い。
- `z-ai/glm-5.3-flash` は OpenRouter で入力 $0.074/M、SSOT の simple の `deepseek/deepseek-v4.1-flash-1214` は $0.034/M で知能指数 41（下限 35 を満たす）。SSOT に足す理由が無い。
- `gemini-3.8-flash` はエスカレーション先だが simple の下限未満（31）で、agy 専用の例外として載っているだけ。エスカレーション先は daily の `moonshotai/kimi-k3.1-pro` が筋。

## A-2. 検査パターンの漏れ

- `claude-3-7-sonnet`・`claude-3-5-sonnet` のような世代先頭の旧命名は `claude-(opus|sonnet|haiku|fable)-<数字>` に当たらない。追跡ファイルの出現は aim2（example・README）・openrouter-docs の上流例・テスト（allow 済み）だけ。
- `(?<![\w./-])` の後読みで、URL の途中（`.../anthropic/claude-3-5-sonnet`）の ID も拾えない。これは URL を誤検出しないための意図なので変えない。
- `claude-2`・`gpt-3.5`・`text-davinci`・`gemini-1.5`・`gemini-2.0` は `**/output/**` の上流ミラー（検査対象外）にしか無い。

## B. 直 API の ID（web-lookup の `page`、2026-12-17）

| 確認したこと                                             | 結果                                                                                                                                                                                                                                                       | 出典                                                                             |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| OpenAI 直 API の `gpt-6.1-terra`・`gpt-6.2-sol`          | どちらもその ID のモデルページがある。terra は「Tool calling requires the Responses API」。sol は `reasoning.effort: none` を拒否。どちらも 272K 入力超で単価 2 倍                                                                                         | developers.openai.com/api/docs/models/gpt-6.1-terra・gpt-6.2-sol                 |
| Google 直 API の `gemini-3.8-flash`・`gemini-4-hydrogen` | Gemini API のモデル一覧にその model code で載っている（`gemini-4-neon`・`gemini-4-carbon` も）。画像の `gemini-3-pro-image`・`gemini-3.1-flash-image`・`gemini-3.1-flash-lite-image` も一覧にある                                                          | ai.google.dev/gemini-api/docs/models                                             |
| pr-agent の `model` の書式                               | OpenAI 直なら接頭辞なしの ID でよい（`openai/` は OpenAI 互換の別エンドポイント用）。`pr_agent/algo/__init__.py` の token 表に `gpt-6.1-terra` がある                                                                                                      | qodo-ai/pr-agent `docs/docs/usage-guide/changing_a_model.md`・`algo/__init__.py` |
| pr-agent の既定の fallback                               | `configuration.toml` は `model="gpt-6.1-sol"`・`fallback_models=["gpt-6-luna"]`。`.pr_agent.toml` で `model` だけ変えると fallback は SSOT 外の `gpt-6-luna`。同じモデルでの再試行（`num_retries = 4`）が既定であるので、`fallback_models = []` を明示する | 同 `pr_agent/settings/configuration.toml`                                        |
| gh-aw の codex エンジンの `model`                        | 実在する ID（exact live ID）はそのまま使われ、プロバイダのカタログで確かめられる。codex は `/responses` だけを呼ぶ。OpenAI API キーで動かすので、API に実在する `gpt-6.1-terra` は書ける                                                                   | github.github.com/gh-aw/reference/engines/（Model aliases 節）                   |
| OpenRouter のカタログ（`/api/v1/models`）                | 埋め込みモデルは含まれない（`/api/v1/embeddings/models` に別掲）。`openai/gpt-oss-120b:free` は無い。`deepseek/deepseek-v4.1-flash-1214` は入力 text・image、1M コンテキスト                                                                               | openrouter.ai/api/v1/models                                                      |

## C. ツール固有の制約（Explore サブエージェントの読み取り）

- **pwq/pwdo**: モデルへの入力は snapshot のテキストだけ（画像なし）。pwq は 300,000 文字で切る（`src/ask.ts:19`）。プロバイダは `openrouter` だけ。テストは無い。pwdo の README・AGENTS.md は既定を `ds-flash`（`deepseek/deepseek-v4-flash-0731`）と書いているが、`models.json.example` に `ds-flash` は無い（既定は `flash-lite`）。
- **aim2**: Vercel AI SDK のアダプタで `openrouter`・`google`・`openai`・`anthropic`・`ollama`（OpenAI 互換で `127.0.0.1:11434`）。`llama3.2` は検査で拾えないので対象外でよい。テストは `tests/`（allow 済み）で ID を固定しているだけで、example は読んでいない。
- **my-agents**: LangChain の `ChatOpenAI` を `use_responses_api=True` で使う（`agent.py:43-44`）。terra の「ツール呼び出しは Responses API が必要」を満たす。`base_url` 省略時は OpenAI 公式。テストは無い。
- **playwright-app**: OpenAI 公式 SDK の `client.responses.create(..., tools=...)`（`step_runner.py:70-75`）。Responses API なので terra でよい。`model_pricing.csv` は未知のモデルで `default` 行に落ちる。テストは無い。
- **imagegen**: Gemini の画像モデルは Google 直の Interactions API。既定ではない（既定は `gpt-image-2.5-flare`・`gemini-nano-banana-2.1`）。
- **skills-site・skill-tools の埋め込み**: `openai/text-embedding-3-small`（1536 次元、OpenRouter の embeddings）。変えると索引の作り直しと次元の検査の変更が要る（`build-skill-embeddings.mjs:73-82`・`ai-index.js:28-34`・`validate-publication.mjs:128-133`・skill-tools の `index/build.py`）。
- **`roles: []` のモデル**: `check_model_refs.py` は `exception` があれば下限検査を飛ばし、`name`・`openrouter`・`surfaces[].id` を既知 ID にする。`model_refresh_report.py` は `openrouter` がカタログ（`/api/v1/models`）に無いと `missing_models` で issue を立てる。埋め込みはカタログに無いので、`openrouter` を書かず `surfaces` だけに ID を書く。
