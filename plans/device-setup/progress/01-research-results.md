# Step 1 調査: 根拠の詳細

> [../01-research-setup-inventory.md](../01-research-setup-inventory.md) の「調査結果」の根拠。確定した内容は Step 1〜5 の本文に反映済みなので、実装時に読み直す必要はない。秘密の値は読んでおらず、キー名と有無だけを見た。調査日は 2026-12-19。

## 環境変数の分類

`requires_env` が `none` でないスキルは 29 件、変数は 40 種。ほかに、環境変数でない値が 2 件ある。

| 分類                       | 変数                                                                                                                                                                                                                                                                                                                                                                 | 一覧での扱い                                |
| -------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------- |
| 認証                       | `OPENROUTER_API_KEY`・`TAVILY_API_KEY`・`CONTEXT7_API_KEY`・`OPENAI_API_KEY`・`GEMINI_API_KEY`・`LINEAR_API_KEY`・`GDEVDOCS_API_KEY`・`AZURE_SPEECH_KEY`・`AZURE_SPEECH_REGION`                                                                                                                                                                                      | 項目の `covers` に入れる                    |
| 認証（解説スキルの例）     | `ANTHROPIC_API_KEY`・`CODEX_API_KEY`・`CURSOR_API_KEY`・`ANTHROPIC_AUTH_TOKEN`                                                                                                                                                                                                                                                                                       | 設定不要。自分のコードで SDK を使うときだけ |
| 出力先・接続先・動作の変更 | `AWSDOCS_MCP_OUTPUT_DIR`・`AWSDOCS_MCP_ENDPOINT`・`GDEVDOCS_MCP_OUTPUT_DIR`・`GDEVDOCS_MCP_ENDPOINT`・`MSLEARN_MCP_OUTPUT_DIR`・`GREPAPP_MCP_OUTPUT_DIR`・`AZSPEECH_OUTPUT_DIR`・`TAVILY_API_BASE_URL`・`TAVILY_OUTPUT_DIR`・`TAVILY_LOG_DIR`・`TAVILY_WRITE_LOG`・`TAVILY_SHOW_LOG_PATH`・`WEB_LOOKUP_OUTPUT_DIR`・`BROWSER_PROFILES_ROOT`・`BROWSER_PROFILES_META` | 設定不要。既定値で動く                      |
| 各ツール本体の変数         | `CLAUDE_CONFIG_DIR`・`CLAUDE_CODE_SUBAGENT_MODEL`・`CLAUDE_CODE_DISABLE_WORKFLOWS`・`CODEX_HOME`・`NO_OPEN_BROWSER`・`ANTHROPIC_BASE_URL`                                                                                                                                                                                                                            | 設定不要。変えたいときだけ                  |
| 送信設定                   | `CLAUDE_CODE_ENABLE_TELEMETRY`・`OTEL_LOGS_EXPORTER`・`OTEL_EXPORTER_OTLP_ENDPOINT`・`OTEL_EXPORTER_OTLP_PROTOCOL`                                                                                                                                                                                                                                                   | `ai-logs-claude` が受け持つ                 |
| 送信設定（本基盤は未使用） | `OTEL_METRICS_EXPORTER`                                                                                                                                                                                                                                                                                                                                              | 設定不要                                    |
| Claude Code が渡す変数     | `CLAUDE_SKILL_DIR`                                                                                                                                                                                                                                                                                                                                                   | `requires_env` から外す                     |
| 環境変数でない             | `python`（`skill-group`）、「Cline Pass subscription …」（`cline-cli-use`）                                                                                                                                                                                                                                                                                          | `requires_env` から外す                     |

### 環境変数の代わりになる設定

| 対象            | ファイルとキー                                                                          | 備考                                                                                  |
| --------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `tav`           | `~/.config/tav/config.toml` の `api_key`                                                | 環境変数が空文字でも、空のまま優先される（`azspeech`・`imagegen`・`gdevdocs` も同じ） |
| `gdevdocs`      | `~/.config/gdevdocs/config.toml` の `api_key`                                           |                                                                                       |
| `azspeech`      | `~/.config/azspeech/config.toml` の `key`・`region`                                     |                                                                                       |
| `imagegen`      | `~/.config/imagegen/config.toml` の `openai_api_key`・`gemini_api_key`                  | 既定のプロバイダは OpenAI                                                             |
| `agent-mailbox` | `~/.config/agent-mailbox/config.toml` の `device`・`url`・`token`                       | `url` と `token` は同じ出どころの組でだけ有効。片方だけ環境変数にするとエラー         |
| `aim`           | `tools/llm/aim/.env` の `OPENROUTER_API_KEY`                                            | 環境変数が優先                                                                        |
| `skill-tools`   | `tools/skill-tools/.env` の `OPENROUTER_API_KEY`                                        | `index search`・`index build` だけ                                                    |
| `ctx7`          | `tools/web-research/ctx7/.env` の `CONTEXT7_API_KEY`                                    | 無くても動く                                                                          |
| `web-lookup`    | 入れたスキルのフォルダの `.env`（`~/.claude/skills/web-lookup/.env` など）の 2 つのキー | ほかの場所の `.env` は読まない                                                        |
| `linear-cli`    | なし（環境変数だけ）                                                                    |                                                                                       |

## Claude Code の管理者設定（managed settings）

公式ドキュメントだけで確かめた。どの端末でも実機では試していない。

- 置き場所は macOS が `/Library/Application Support/ClaudeCode/`、Linux と WSL が `/etc/claude-code/`、Windows が `C:\Program Files\ClaudeCode\`。`managed-settings.json` のほか、`managed-settings.d/*.json` に分けて置ける。
- 手元の CLI、VS Code・JetBrains 拡張、デスクトップアプリの Code タブ、Agent SDK が読む。
- WSL は既定で `/etc/claude-code` だけを読む。Windows 側のファイルは `wslInheritsWindowsSettings` を付けたときだけ届く。
- `env` も書ける。優先順位は最上位で、`--settings` でも上書きできない。`OTEL_EXPORTER_OTLP_HEADERS` を管理者設定に書くと、利用者側の送信先の変数は起動時に外される。
- JSON として壊れたファイルがあると Claude Code は起動しない。読む権限が無いファイルは無視して起動し、`/status` と `claude doctor` に出る。

参照:

- https://code.claude.com/docs/en/managed-settings.md
- https://code.claude.com/docs/en/settings.md （優先順位）
- https://code.claude.com/docs/en/settings-reference.md （`env`・`cleanupPeriodDays`・`wslInheritsWindowsSettings`）
- https://code.claude.com/docs/en/monitoring-usage.md （送信先の固定）

### 同期の状態（settings-multi-host の `origin/main`）

| 端末             | `claude` の pair | 正本の `settings.json` の `env` |
| ---------------- | ---------------- | ------------------------------- |
| `lenovo-windows` | 有効             | 無い                            |
| `gmktec-wsl`     | 有効             | 無い                            |
| `lenovo-wsl`     | 無効（定義だけ） | 無い                            |
| `mac`            | pair が無い      | —                               |

`~/.codex/config.toml` を同期する端末は無い（`mac` が同期するのは `AGENTS.md` だけ）。

先方の `env-unification` プランも、`settings.json` を含む pair が有効な端末では Claude の `env` への書き込みを拒否する方針で、今回の結論と矛盾しない。

## agent-log-archive の成功時刻

- `temp/state.json` の `tools.<ツール>.succeeded_at`。対象は `claude`・`cursor`・`cline`・`kilo`・`antigravity`・`codex` の 6 つ（`upload.py` の `TOOLS`）。
- 進むのは、終了コード 0・欠けたセッション無し・警告無しのときだけ。警告が出た回は、アップロードできた分があっても進まない。
- ログの無い空のホームで `agent-logs export` を 6 ツールとも実行し、すべて終了コード 0・警告 0 だった。使っていないツールも成功として進むので、「全部」を条件にできる。
- `mac` の実ログでも 6 ツールとも終了コード 0・警告 0。セッション数は claude 1269、codex 540、kilo 48、cursor 27、cline と antigravity は 0。出力は件数だけ数えて捨て、アップロードはしていない。

## Codex

- フックの信頼は `~/.codex/config.toml` の `[hooks.state]` に、`<hooks.json の絶対パス>:<イベント>:<グループ番号>:<フック番号>` のキーと `trusted_hash` で残る。`mac` の `hooks.json` の 9 件と突き合わせると 8 件にあり、**`SessionStart` の `agent_mailbox.py` だけ無かった**。
- `trusted_hash` の計算方法は調べていない。分かるのは記録の有無までで、登録を変えた後の「古い信頼」は見分けられない。
- `[otel]` は今の公式設定にもある。`exporter` の `otlp-http` に `endpoint`・`protocol`・`headers` を書き、公式の例の `endpoint` も `/v1/logs` まで含む。参照: https://developers.openai.com/codex/config-advanced.md 、 https://developers.openai.com/codex/config-reference.md
- TLS 化後の受け口への送信は試していない（`mac` に `infra/ai-logs/.env` が無く、外部への送信にもなるため）。

## `mac` のその他の状態

- フックの `python3` は、調査したシェルの PATH では Homebrew の 3.14.7。`/usr/bin/python3` は 3.9.6 で、`agent_mailbox` が使う `tomllib` が無い。
- `TAVILY_API_KEY`・`CONTEXT7_API_KEY` は `~/.claude/settings.json` の `env` にある。`OPENROUTER_API_KEY` は無いが、`aim` も `aim` を呼ぶフックも入れていないので影響しない。
- `azspeech`・`imagegen` は CLI と `config.toml` がある（キーの中身は見ていない）。
- `codegraph`・`.mcp.json`・`.claude/skill-tools.hooks.yaml`・ルートの `skill-tools.yaml`・`tools/llm/aim/models.json` は無い。
