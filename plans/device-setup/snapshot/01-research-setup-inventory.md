---
type: Plan Step
status: ready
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

（実行時に、確定した項目の表・4 の結論・参照 URL を書く。Step 2〜5 に影響する事実は各ステップの本文にも反映する）

## 進め方

- **実行主体**: メインのエージェント。`requires_env` の分類は読み取り専用のサブエージェントに任せてよい。必須・任意の最終判断と 4 の結論はユーザーに確認する。
- **TODO化**: 「項目の確定」「環境変数の分類」「`settings.json` の衝突」の 3 項目。
- 秘密の値は読まない・出さない。キー名と有無だけを見る。
