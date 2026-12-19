---
type: Plan Step
status: implementing-done
---

# Step 1: 必要な設定の棚卸し

## やること

端末ごとに要る設定をすべて挙げ、それぞれ「必須か任意か」「いつ要るか」「どう確かめるか」「どう直すか」を決めて、Step 2 の yaml にそのまま写せる表にする。

## 調査観点

### 1. 項目の一覧を確定する

下は 2026-12-19 時点の候補。漏れは `registry/repo-tools.yaml`・フックの `catalog.json`・登録済みスキルの `requires_env`・`registry/local-configs.yaml`・`infra/*/README.md`・ルートの `README.md`「取得」から拾う。

| 項目                    | 区分     | 要る場面                                                               | 確かめ方の案                                                                                |
| ----------------------- | -------- | ---------------------------------------------------------------------- | ------------------------------------------------------------------------------------------- |
| `ai-logs-claude`        | 必須     | Claude Code を使う端末                                                 | `~/.claude/settings.json` の `env` に 5 キー。プロトコルとポートが今の仕様と一致            |
| `ai-logs-codex`         | 要判断   | Codex を使う端末（`mac`）                                              | `~/.codex/config.toml` の `[otel]`。TLS 化の後は送信未検証                                  |
| `agent-log-archive`     | 必須     | 全端末（WSL は Windows と別）                                          | `.env` の接続文字列、`state.json` の最終成功時刻が数日以内                                  |
| `agent-mailbox`         | 必須     | CLI かフックを入れた端末                                               | `~/.config/agent-mailbox/config.toml` の `device`・`url`・`token`                           |
| `web-lookup-keys`       | 要判断   | `web-lookup` を入れた端末                                              | `TAVILY_API_KEY`・`CONTEXT7_API_KEY`（環境変数かスキルの `.env`）。無くても他の系統は動く   |
| `openrouter-key`        | 必須     | `aim`・スキル検索・aim を呼ぶフック（`summarize_read` など）を使う端末 | `OPENROUTER_API_KEY`                                                                        |
| `azspeech`・`imagegen`  | 任意     | それぞれの CLI を入れた端末                                            | 環境変数か `~/.config/<ツール>/config.toml`。`imagegen` は 2 つのキーのどちらか             |
| その他のキー            | 任意     | 使う CLI を入れた端末                                                  | `LINEAR_API_KEY`・`GDEVDOCS_API_KEY` など                                                   |
| `skill-tools-config`    | 必須     | 全端末                                                                 | グローバル設定があり、`source` を読める                                                     |
| `hook-runtime`          | 必須     | フックを入れた端末                                                     | 起動する Python（Windows は `python`、他は `python3`）が 3.11 以上                          |
| `codex-hook-trust`      | 必須     | Codex にフックを入れた端末                                             | 自動で確かめられるか調べる。無理なら手動確認                                                |
| `notify-helper`         | 要判断   | macOS で `notify` を入れた端末                                         | `CodexNotify.app` の有無                                                                    |
| `claude-plugins`        | 要判断   | Claude Code を使う端末                                                 | `settings.json` の `enabledPlugins`・`extraKnownMarketplaces`。`mac`・`gmktec-wsl` には無い |
| `codegraph`             | 要判断   | このリポジトリを開発する clone                                         | CLI と索引、`.mcp.json`。`AGENTS.md` が使用を求めているが、`mac` の PATH に無い             |
| `workflow-*`            | 任意     | `claude-docker`・`issue-to-pr`・`agentflow`・`automation` を使う端末   | それぞれの `config.toml`・`.env`・`config/*.yaml`                                           |
| `mcps-*`                | 任意     | `memo`・`dynamic_prompt` を手元で動かす端末                            | それぞれの `.env`                                                                           |
| `skill-tools-telemetry` | 対応不要 | —                                                                      | 既定で送る。止めるときだけ設定する                                                          |
| `checkout-*`            | 任意     | このリポジトリを開発する clone                                         | Git hooks、Junction、作業ブランチ名、`.claude/skill-tools.hooks.yaml`、`models.json`        |

### 2. 必須と任意の基準

「無いと、入れたものが黙って働かない」なら必須、「その機能を使うときにエラーで気づける」なら任意、という案でよいかを上の表に当てて確かめる。

### 3. 環境変数の分類

登録済みスキルの `requires_env`（宣言は約 30 件、変数は約 40 種）を、必須・任意（出力先や接続先の上書き）・環境変数でない値に分ける。環境変数の代わりに設定ファイルでもよいもの（`tav`・`azspeech`・`imagegen`・`gdevdocs`・`agent-mailbox`）は、そのファイルとキー名も控える。

### 4. Claude Code の `settings.json` とトークンの衝突

`settings.json` をファイルごと同期する端末で、送信設定が消えず、トークンも git に入らない置き方を 1 つに決める。

| 案                                                     | 利点                       | 確かめること                                                                 |
| ------------------------------------------------------ | -------------------------- | ---------------------------------------------------------------------------- |
| A. `SYNC` の後に毎回 `just env-install`                | 今すぐできる               | `--pull` でトークンが入る問題は残る                                          |
| B. 端末の管理者設定（managed settings）に `env` を置く | 同期するファイルと分かれる | 各 OS の場所、管理者権限、VS Code 拡張と WSL に効くか                        |
| C. settings-multi-host の同期が `env` を対象外にする   | 仕組みとして確実           | SettingsSync の改修。先方の `env-unification`・`wsl-env-sync` プランとの関係 |

C は別リポジトリの判断になるので、A か B で先に動かせるかを見る。B は公式ドキュメントで確かめる（`claude-code-docs`・`web-lookup` スキル）。

### 5. 確かめ方の細部

- `infra/agent-log-archive/temp/state.json` の成功時刻の扱い。ツール別（`tools.<ツール>.succeeded_at`）で、警告が出た回は、アップロードできていても進まない。「どれか 1 つ」「全部」のどちらで見るかと、許容日数を決める
- Codex の `[otel]` が今の TLS の受け口に届くか（`mac` で試す。外部への送信なので先にユーザーに確認する）
- Claude Code の `cleanupPeriodDays` を必須の項目に入れるか（アーカイブが毎日動けば既定の 30 日で足りる）

## 調査結果

根拠・環境変数の全分類・参照 URL は [progress/01-research-results.md](progress/01-research-results.md)。必須・任意の範囲、送信設定の置き場所、Codex の扱い、アーカイブの判定は 2026-12-19 にユーザーが決めた。

### 基準

無いと入れたものが黙って働かないなら**必須**、使うときにエラーや表示で気づけるなら**任意**。条件（「要る端末」）に当たらない端末では調べない。

### 必須の項目

| `id`                 | profile | 要る端末                                                                    | 確かめ方                                                                                                                                                                                                                                    | 直し方                                                    |
| -------------------- | ------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------- |
| `ai-logs-claude`     | `owner` | 全端末                                                                      | Claude Code の `env`（管理者設定か `~/.claude/settings.json` のどちらか）に 5 キー。`CLAUDE_CODE_ENABLE_TELEMETRY` は `1`、`OTEL_LOGS_EXPORTER` は `otlp`、プロトコルは `http/protobuf`、送信先は `https` でポート `4318`。ヘッダは有無だけ | `just env-install`（Step 3）。トークンの入力は本人        |
| `ai-logs-codex`      | `owner` | `codex` が PATH にある                                                      | `~/.codex/config.toml` の `otel.exporter.otlp-http`。`endpoint` は `https`・ポート `4318`・末尾 `/v1/logs`、`protocol` は `binary`、`headers` の `Authorization` は有無だけ                                                                 | Step 3 で作るコマンド。トークンの入力は本人               |
| `agent-log-archive`  | `owner` | 全端末（WSL と Windows は別）                                               | `infra/agent-log-archive/.env` の `AZURE_STORAGE_CONNECTION_STRING` と、`temp/state.json` の 6 ツールすべての `succeeded_at` が 7 日以内                                                                                                    | `.env` を入れ、1 回アップロードし、定期実行を登録（本人） |
| `agent-mailbox`      | `owner` | `agent-mailbox` が PATH にあるか、フック `agent_mailbox` を入れた           | `~/.config/agent-mailbox/config.toml` の `device`・`url`・`token`、または同じ 3 つの環境変数                                                                                                                                                | 端末を登録し `agent-mailbox init`（本人）                 |
| `skill-tools-config` | —       | 全端末                                                                      | `~/.config/skill-tools/skill-tools.yaml` があり、`source` を読める                                                                                                                                                                          | `skill-tools config init`                                 |
| `hook-runtime`       | —       | フックを 1 つでも入れた                                                     | Windows は `python`、他は `python3` が 3.11 以上                                                                                                                                                                                            | 新しい Python を PATH の先に置く                          |
| `codex-hook-trust`   | —       | Codex にフックを入れた                                                      | `~/.codex/hooks.json` の各フックに対応する記録が `config.toml` の `[hooks.state]` にある                                                                                                                                                    | Codex の `/hooks` で信頼する（本人）                      |
| `hook-aim-key`       | —       | `summarize_read`・`summarize_webfetch`・`translate_prompt` のどれかを入れた | `aim` が PATH にあり、`OPENROUTER_API_KEY` が環境変数か `tools/llm/aim/.env` にある                                                                                                                                                         | キーを設定する（本人）                                    |

### 任意の項目

| `id`              | 要る端末                                            | 確かめ方                                                                                                                                         |
| ----------------- | --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `web-lookup-keys` | スキル `web-lookup` を入れた                        | `TAVILY_API_KEY`・`CONTEXT7_API_KEY`（環境変数か、入れたスキルの `.env`）。無い系統は `available` が `unavailable` と出す                        |
| `openrouter-key`  | `aim`・`aim2`・`pwq`・`pwdo` のどれかが PATH にある | `OPENROUTER_API_KEY`。`skill-tools index` も使う                                                                                                 |
| `tav-key`         | `tav` が PATH にある                                | `TAVILY_API_KEY` か `~/.config/tav/config.toml` の `api_key`                                                                                     |
| `gdevdocs-key`    | `gdevdocs` が PATH にある                           | `GDEVDOCS_API_KEY` か `~/.config/gdevdocs/config.toml` の `api_key`                                                                              |
| `azspeech-key`    | `azspeech` が PATH にある                           | 環境変数か `~/.config/azspeech/config.toml` の `key`・`region`                                                                                   |
| `imagegen-key`    | `imagegen` が PATH にある                           | `OPENAI_API_KEY`・`GEMINI_API_KEY`（または `config.toml` の同名の小文字キー）のどちらか                                                          |
| `linear-key`      | `linear-cli` が PATH にある                         | `LINEAR_API_KEY`                                                                                                                                 |
| `my-agents-key`   | `my-agents` が PATH にある                          | `OPENAI_API_KEY`                                                                                                                                 |
| `notify-helper`   | macOS で `notify` を入れた                          | `~/Library/Application Support/agent-tooling/notify/` のエージェント別の `.app`。無くても `osascript` で通知は出るが、消えない                   |
| `checkout-*`      | このリポジトリを開発する clone                      | Git hooks、Junction、作業ブランチ名、`.claude/skill-tools.hooks.yaml`、`skill-tools.yaml`、使う CLI の `models.json`、`codegraph` と `.mcp.json` |
| `workflow-*`      | それぞれの仕組みを使う clone                        | `claude-docker`・`issue-to-pr`・`agentflow` の `config.toml` と `.env`、`automation` の `config/*.yaml`、`playwright-app` の `.env`              |
| `mcps-*`          | `memo`・`dynamic_prompt` を手元で動かす clone       | それぞれの `.env`                                                                                                                                |

### 設定不要とするもの（理由つきで載せる）

- `skill-tools` のテレメトリ（既定で送る）、`infra/skill-tools-telemetry`、`infra/azure-speech`（端末側は `azspeech-key` が受け持つ）。
- 各 `terraform.tfvars`（基盤を作る人だけ）、`sharing-browser-with-user` の `.env`（既定値で動く）、`.vscode/settings.json`・`.codex/config.toml`（好みの設定）。
- Claude Code のプラグイン（`enabledPlugins`）。スキルは skill-tools で入れるので、無くても壊れない。
- `cleanupPeriodDays`。アーカイブの許容が 7 日なので、既定の 30 日で消える前に気づける。
- 出力先・接続先の上書きと、解説スキルが例に挙げるだけの環境変数。

### `settings.json` とトークンの衝突

**`settings.json` を同期する端末（今は `lenovo-windows`・`gmktec-wsl`）だけ管理者設定に置く**（案 B）。同期しない `mac` は今の `~/.claude/settings.json` のまま。`lenovo-wsl` は pair が無効なので今は後者で、有効にするなら先に管理者設定へ移す。

- 別ファイル `managed-settings.d/ai-logs.json` なので、`SYNC` で消えず、`--pull` でも取り込まれない。CLI と VS Code 拡張が読む。WSL は Windows と別に `/etc/claude-code/` に要る。
- 最優先で効くので、`--settings` で送信先を一時的に変える試験はその端末では効かない。
- 公式ドキュメントでの確認だけで、実機では未検証。Step 5 で確かめる。

### `mac` で新たに見つかった不足

Codex の `SessionStart` に登録した `agent_mailbox` だけ信頼の記録が無い。端末設定を済ませても、`/hooks` で信頼するまで Codex では動かない見込み。

### 未検証で残したこと

- Codex から TLS の受け口への送信。`mac` に `infra/ai-logs/.env` が無く、外部への送信でもあるので、Step 3 でユーザーの了承を得て試す。
- 管理者設定の実機での動作（上記）。

## 計画との差分

- `ai-logs-codex` は「要判断」から**必須**にした（ユーザーの決定）。設定の自動化と送信の確認を Step 3 に足した。
- `openrouter-key` は、黙って失敗するフック用の `hook-aim-key`（必須）と、エラーで気づける CLI 用（任意）に分けた。
- `codex-hook-trust` は記録の有無まで自動で確かめられると分かった。`claude-plugins` は一覧から外した。

## 進め方

- **実行主体**: メインのエージェント。`requires_env` の分類は読み取り専用のサブエージェントに任せてよい。必須・任意の最終判断と 4 の結論はユーザーに確認する。
- **TODO化**: 「項目の確定」「環境変数の分類」「`settings.json` の衝突」の 3 項目。
- 秘密の値は読まない・出さない。キー名と有無だけを見る。
