# Step2 調査結果（生データ）

2026-12-06 に `skills/plugins/ai-tools-knowledge/skills/` の取得スクリプトを読んで集めた。要約と判断は [../02-research-ai-tools-generators.md](../02-research-ai-tools-generators.md)、反映先は [../03-add-ai-tools-targets.md](../03-add-ai-tools-targets.md)。

## スクリプトごとの表

パスは `skills/plugins/ai-tools-knowledge/skills/` からの相対。大きさは 2026-12-06 時点のコミット済み出力。

| スキル              | スクリプト                            | 出力                                                                                                                          | 出力の git 追跡                                | 大きさ      | 前提                                                             | 毎回変わる行                                  |
| ------------------- | ------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- | ----------- | ---------------------------------------------------------------- | --------------------------------------------- |
| antigravity-docs    | `download_antigravity_reference.py`   | `output/llms.txt`                                                                                                             | **無視**（スキル内 `.gitignore` の `output/`） | 手元に無し  | ネットワーク（requests）                                         | `fetched_at:`（frontmatter）                  |
| agy-cli-docs        | `generate_agy_help_yaml.py`           | `output/help_result.yaml`                                                                                                     | 追跡                                           | 169 行      | `agy` CLI（この Mac には無い）                                   | `fetched_at:`、`version:`                     |
| cline-docs          | `scripts/download_cline_reference.py` | `output/llms.txt`・`output/llms-full.txt`                                                                                     | 追跡（`output/temp/` は無視）                  | 18KB・650KB | ネットワーク                                                     | `fetched_at:`                                 |
| cline-cli-docs      | `generate_cline_help_yaml.py`         | `output/help_result.yaml`                                                                                                     | 追跡                                           | 89 行       | `cline` CLI（無い）                                              | `fetched_at:`、`version:`                     |
| codex-docs          | `download_codex_reference.py`         | `output/llms.txt`・`output/llms-full.txt`                                                                                     | **無視**（スキル内 `.gitignore` の `output/`） | 手元に無し  | ネットワーク（urllib）                                           | `fetched_at:`                                 |
| codex-cli-docs      | `generate_codex_help_yaml.py`         | `output/help_result.yaml`                                                                                                     | 追跡                                           | 103 行      | `codex` CLI（有り）                                              | `fetched_at:`、`version:`                     |
| copilot-cli-docs    | `generate_copilot_help_yaml.py`       | `output/help_result.yaml` + `output/topics/*.txt` + `output/commands/*.txt`（毎回作り直し、消えたコマンドのファイルは消える） | 追跡（計 74 ファイル）                         | 456KB       | `copilot` CLI（有り）                                            | `fetched_at:`、`version:`                     |
| cursor-docs         | `download_cursor_reference.py`        | `output/llms.txt`                                                                                                             | 追跡                                           | 11KB        | ネットワーク                                                     | `fetched_at:`                                 |
| cursor-cli-docs     | `generate_cursor_agent_help_yaml.py`  | `output/help_result.yaml`                                                                                                     | 追跡                                           | 87 行       | `agent` CLI（無い）                                              | `fetched_at:`、`version:`                     |
| github-copilot-docs | `download_copilot_reference.py`       | `output/llms.txt`                                                                                                             | 追跡                                           | 28KB        | ネットワーク                                                     | `fetched_at:`                                 |
| kilo-code-docs      | `download_kilo_docs_reference.py`     | `output/llms.txt`                                                                                                             | 追跡                                           | 1.4MB       | ネットワーク                                                     | `fetched_at:`                                 |
| kilo-cli-guide      | `generate_kilo_help_yaml.py`          | `output/help_result.yaml`                                                                                                     | 追跡                                           | 112 行      | `kilo` CLI（無い）                                               | `fetched_at: "..."`（引用符付き）、`version:` |
| ai-chat-apps        | `download_index.py all`               | `output/claude-index.md`・`output/chatgpt-index.md`                                                                           | 追跡                                           | 63KB・118KB | ネットワーク。chatgpt はコレクションを 1 秒間隔で巡回（約 1 分） | `fetched_at:`・`generated_at:`                |
| vscode-copilot-docs | `generate_copilot_excerpt.py`         | `output/copilot-excerpt.md`                                                                                                   | 追跡                                           | 25KB        | `aim` CLI（LLM 呼び出し）、`others/vscode-docs` の出力           | —                                             |

## 共通の挙動

- `--force`: 全スクリプトで「24 時間（ai-chat-apps は 3 日）の鮮度チェックを飛ばして取り直す」という同じ意味。`vscode-copilot-docs` だけは「既存の excerpt を上書きする」意味で、性質が違う。
- `fetched_at` は全スクリプトが先頭（frontmatter か YAML のトップ）に書く。既定の `^\s*fetched_at:.*$` で全部落とせる（kilo の引用符付きも行ごと一致）。
- CLI ヘルプ系は先頭に `version:` を書く。CLI を上げただけでヘルプが同じでも差分が出る。
- `agy-cli-docs` のコミット済み出力は Windows で作られている（`usage: 'Usage of agy.exe:'`）。Mac で取り直すと `agy.exe` → `agy` の差分が出る見込み。

## 仕組みに乗らない・乗せにくいもの

- `ai-chat-apps/download_url_index.py` は `download_index.py` が import する部品（単独で叩くと `urls.md` を書く汎用ツール）。`fetch_claude_pages.py` は指定 URL の記事を `output/temp/` に取る都度取得。どちらも追随対象の取得スクリプトではない。
- `vscode-copilot-docs` の excerpt は上流の取得ではなく、LLM による選別の結果（README の手順で人がレビューしてから置く）。上流は `others/vscode-docs` の `llms.txt` で、本プランの対象外（others）。

## CATALOG.md

`ai-tools-knowledge/skills/CATALOG.md` は各スキルのフロントマター（`requires_skills`、`Sources`/`Depends on` コメント）をそのまま載せている。例: `antigravity-memory` は `requires_skills: antigravity-docs, antigravity-skills`。対象の `*-docs` に依存するスキルは `requires_skills` とスキル名の接頭辞から拾える。
