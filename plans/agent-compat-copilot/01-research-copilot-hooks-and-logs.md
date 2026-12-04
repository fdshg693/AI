---
type: Plan Step
status: implementing-done
---

# Step 1: Copilot の hooks 契約とローカルログの事前調査

> [00-overview.md](00-overview.md) の続き。コードは書かない。確定した前提は 02〜05 の本文へ直接反映する。

## やること

GitHub Copilot（Copilot CLI・VS Code agent mode・Copilot cloud agent）の hooks の登録場所・書式・イベント・stdin/stdout 契約と、Copilot がローカルに残す会話ログの所在・形式を調べ、要約と参照 URL を「調査結果」に残す。手元に Copilot CLI / VS Code があれば実データで構造だけ確かめる（本文は記録しない）。

## 調査観点・キーワード

### hooks（03・04 の前提）

- 登録場所: リポジトリの `.github/hooks/*.json` か、ユーザー単位（`~/.copilot/` 配下）の場所はあるか。プラグイン同梱のルート `hooks.json` との関係
- 書式: トップレベル（`version`・`hooks`）、イベントごとの配列要素のキー（`type`・`bash`・`powershell`・`cwd`・`timeoutSec`・`env` など）。Windows で何が使われるか（`powershell` キーの要否）
- イベント名と発火条件: `sessionStart`・`sessionEnd`・`userPromptSubmitted`・`preToolUse`・`postToolUse`・`errorOccurred`・停止系（`agentStop`/`subagentStop` 等）の有無。matcher の有無
- stdin JSON: 共通フィールド（`timestamp`・`cwd`・セッション ID の有無）、ツール名と引数（`toolName`・`toolArgs` が JSON 文字列か）、ツール名の一覧（CLI: `view`/`edit`/`create`/`bash`/`powershell`…、VS Code: 別名か）
- stdout: `preToolUse` の `permissionDecision` 以外に、モデルへ文脈を足すチャネル（`additionalContext` 相当）があるか。無出力・exit code の扱い
- VS Code: agent hooks が読む場所と形式（Copilot 形式か Claude 形式か、`.claude/settings.json` の hooks も読むか）。**このリポジトリは Claude 用フックを `.claude/settings.json` に登録しているので、VS Code がそれも実行するなら二重実行・agent 名の誤記録が起きる**
- cloud agent: 同じ `.github/hooks/` を読むか、実行環境（Linux のみ・ネットワーク制限）
- セッションの親子: サブエージェントのイベントを区別できるか、プロセス PID を取れるか（`agent_sessions` の `pid_source`）
- ネスト `AGENTS.md` のネイティブ読み込みの範囲（`nested_agents_md` が要るか）

### ログ（05 の前提）

- Copilot CLI: `~/.copilot/` 配下（`session-state/`・`history-session-state/`・`logs/`・`config.json`）のどれが会話か、JSON/JSONL のレコード構造、時刻・モデル・トークン・cwd の有無、`COPILOT_HOME` 等の上書き
- VS Code Copilot Chat: `%APPDATA%/Code/User/workspaceStorage/<hash>/chatSessions/*.json(l)`・`globalStorage/emptyWindowChatSessions/`・`state.vscdb` のどれに何があるか、ワークスペースとの対応（`workspace.json`）、Insiders/Cursor 等の派生との切り分け
- 秘密情報: 読んではいけないファイル・フィールド（トークン、`config.json` の認証情報、MCP の env）
- 既存知識の確認: `github-copilot-observability-docs`（`~/.copilot/logs/`・config dir reference）、`copilot-cli-docs`（`--log-dir`・`--resume`）

## 調査結果

調査日 2026-12-04。手元の Copilot CLI は調査中に 1.0.80 → 1.0.120 へ自動更新された（実測は 1.0.120）。実データは構造（キー名・型・件数）だけを見て、本文は記録していない。

### hooks

**ホストは 1 つにまとまる。** VS Code（Session Target が Copilot のとき）、Copilot app、Copilot CLI は同じ「Copilot ハーネス」で、hooks の書式も読む場所も同じ。cloud agent は同じ書式を読むが、使えるイベントが少なく Linux だけ。VS Code の旧 "Local" ハーネス（`chat.hookFilesLocations`・`chat.useClaudeHooks`）は非推奨の移行対象で、対応しない。→ agent は `copilot` 1 つでよい。

- **読む場所**（すべて合算して実行。同じイベントなら全部走る）: ポリシー（Windows `C:\ProgramData\GitHub\Copilot\policy.d\*.json`・レジストリ、POSIX `/etc/github-copilot/policy.d/`）→ ユーザー `~/.copilot/hooks/*.json`（`$COPILOT_HOME/hooks/`）→ リポジトリ `.github/hooks/*.json` → 設定ファイル内の `hooks`（`.github/copilot/settings{,.local}.json`、**リポジトリの `.claude/settings{,.local}.json`**、`~/.copilot/settings.json`。`~/.copilot/config.json` は読まない。`~/.claude/settings.json` も読まない）→ プラグインの `hooks.json`。カスタムエージェントの frontmatter に書く `hooks` もある
- **信頼**: リポジトリのフック（`.github/hooks/`・リポジトリの設定ファイル）は、フォルダーを信頼するまで走らない。`-p` モードでは `--trust-folder` を付けて初めて走った（実測）
- **書式**: `{"version": 1, "hooks": {"<event>": [entry, ...]}}`。entry は `type`（`command` が既定。`http`・`prompt` もある）、`bash` / `powershell` / `command`（`command` は両方の代わり。Windows は PowerShell で実行）、または CLI だけの `exec`+`args`（シェルを通さない）、`cwd`（リポジトリルート基準）、`env`、`timeoutSec`（既定 30。`timeout` は別名）、`matcher`（`^(?:PATTERN)$` の正規表現）。Claude Code の入れ子 `{matcher, hooks: [...]}` も読む（changelog）。ファイル単位の `disableAllHooks`
- **環境変数**: `COPILOT_PROJECT_DIR`（`CLAUDE_PROJECT_DIR` としても渡る。実測）、`COPILOT_HOOK_DIR`（フックファイルのあるディレクトリ）、`COPILOT_HOOK_DEPTH`、プラグインでは `COPILOT_PLUGIN_ROOT`/`CLAUDE_PLUGIN_ROOT`。**Copilot 本体の PID やセッション ID は環境変数に無い**。フックはシェル経由で起動され、`ppid` は呼び出しのたびに違うシェルになる（実測）→ `agent_sessions` の `pid_source` は「不明」扱い
- **イベント**（CLI は全部。cloud は `notification`・`permissionRequest` が無効）: `sessionStart`（`source`: startup/resume/new）・`sessionEnd`（`reason`: complete/error/abort/timeout/user_exit。`/clear` でも発火）・`userPromptSubmitted`・`userPromptTransformed`・`preToolUse`・`postToolUse`・`postToolUseFailure`・`permissionRequest`・`agentStop`（ターン終了。`sessionEnd` とは別）・`subagentStart`・`subagentStop`・`errorOccurred`・`preCompact`・`notification`（非同期・fire-and-forget。`notification_type`: `permission_prompt`・`elicitation_dialog`・`agent_idle`・`agent_completed`・`shell_completed`・`shell_detached_completed`）。CWD 変更のイベントは無い
- **ペイロードはイベント名の書き方で 2 系統**: camelCase 名（`sessionStart`）は camelCase フィールド（`sessionId`・数値ミリ秒の `timestamp`・`cwd`・`toolName`・`toolArgs`（オブジェクト。実測）・`toolCallId`・`transcriptPath`）。PascalCase 名（`SessionStart`）は Claude 互換の snake_case（`hook_event_name`・`session_id`・ISO 8601 の `timestamp`・`tool_name` は Claude のツール名（`view`→`Read` など）・`tool_input`・`tool_use_id`）。サブエージェント内のイベントには `agentId`・`agentType`・`parentAgentId` が付く。`agentStop` の `transcriptPath` は `~/.copilot/session-state/<id>/events.jsonl`（実測）
- **出力**: 最終的に stdout 全体を 1 つの JSON として読む（`{"type":"progress"}` の行は除く）。空・不正 JSON は「出力なし」。文脈を足せるのは `sessionStart`・`subagentStart`・`postToolUse`・`postToolUseFailure`・`notification` の `additionalContext`。`userPromptSubmitted` は、リファレンスでは「設定ファイルのフックの出力は捨てる」、`copilot help hooks` では「`additionalContext` を足せる」と食い違う（未確認）
- **exit code**: 0 で stdout を解釈。2 は警告（`preToolUse`・`permissionRequest` では拒否）。その他の非 0 は失敗として記録して続行。**ただし `preToolUse` だけは非 0・クラッシュで拒否（fail-closed）**。タイムアウトはどのイベントでも続行
- **ネストした `AGENTS.md`**: Copilot CLI は「リポジトリルート・cwd・その間・作業中のファイルまでのパス上のディレクトリ」の `AGENTS.md`・`CLAUDE.md` を自分で読む。`.claude/rules/**/*.md` と `.github/instructions/**/*.instructions.md` も読む（`applyTo` で範囲を絞る）。→ `nested_agents_md`・`scoped_rules` の Copilot 版は不要（`.claude/rules` の `paths:` frontmatter を尊重するかは未確認）
- **このリポジトリへの影響（実測）**: Copilot はリポジトリの `.claude/settings.json` の Claude 用フックも読む。文字列の `command` で書かれたエントリは PascalCase のペイロードで実際に走った。`command: "python"` + `args: [...]`（アンブレラの `.claude/settings.json` の書き方）は `args` が捨てられ、`python` だけが起動して stdin のペイロードを Python として読む。結果として、`false`/`true` を含むペイロード（`Stop` など）では exit 1 で「repo settings のフックが失敗」と記録され、含まないもの（`SessionStart`）は何もせずに成功する。どちらでもスクリプトは走らないので二重記録は起きないが、ログに失敗が残る。Copilot が将来 `args` を受け付ければ、Claude 用フック（`agent: claude` で記録）が Copilot でも走る → 03・06 に注意として書く

参照: <https://docs.github.com/en/copilot/reference/hooks-reference>、<https://docs.github.com/en/copilot/concepts/customizations/hooks>、<https://code.visualstudio.com/docs/agent-customization/hooks>、<https://code.visualstudio.com/docs/agent-customization/migrate-customizations>（「Migrate hooks」）、<https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-custom-instructions>、`copilot help hooks`・`copilot help environment`・`copilot help config`（1.0.120）、CLI 同梱の `changelog.json`

### ログ

**正本は `$COPILOT_HOME/session-state/<session-id>/`（既定 `~/.copilot/`）で、CLI と VS Code の Copilot ハーネスのセッションが同じ場所に残る。**

- `session-state/<id>/events.jsonl`: 1 行 1 イベント `{type, data, id, timestamp(ISO), parentId}`（親子でつながる）。主な `type`: `session.start`（`data.sessionId`・`producer`（実測は常に `copilot-agent`）・`copilotVersion`・`startTime`・`selectedModel`・`context.cwd`）、`session.context_changed`（`cwd`・`gitRoot`・`branch`）、`session.model_change`、`user.message`（`content`・`transformedContent`）、`system.message`、`instruction.update`、`assistant.turn_start`/`turn_end`、`assistant.message`（`model`・`content`・`toolRequests`・`outputTokens`・`reasoningText`）、`tool.execution_start`（`toolCallId`・`toolName`・`arguments`）、`tool.execution_complete`（`success`・`result`）、`external_tool.requested`/`completed`、`hook.start`/`hook.end`（`hookType`・`success`・`error`）、`session.usage_record`（`usage.model`・`inputTokens`・`outputTokens`・`cacheReadTokens`・`cacheWriteTokens`・`reasoningTokens`・`duration` など。API 呼び出しごと）、`session.usage_checkpoint`、`session.shutdown`（`modelMetrics[<model>].usage` の合計、`codeChanges`、`currentModel`、`shutdownType`）
- `session-state/<id>/workspace.yaml`: `id`・`cwd`・`git_root`・`branch`・`client_name`・`name`・`summary_count`・`created_at`・`updated_at`。**`client_name` でホストを区別できる**（CLI は `github/cli`、VS Code は `sdk` で、隣に `vscode.metadata.json`（`origin`・`created`・`modified`）がある）。`events.jsonl` の無いディレクトリもある（始めただけのセッション）
- そのほか同じディレクトリに `session.db`（SQLite、エージェント間の `inbox_entries`）、`checkpoints/`・`files/`・`research/`・`rewind-file-snapshots/`・`plan.md`、`<id>.lock`・`inuse.<pid>.lock` などのロックファイル
- `session-store.db`（SQLite）: セッション検索用の索引（`sessions`（`cwd`・`repository`・`host_type`・`branch`・`summary`）・`turns`・`assistant_usage_events`（トークン）・FTS の `search_index`）。生成物なので正本にはしない
- `logs/process-<timestamp>-<pid>.log`: プロセスのログ（7 日・50 件で自動削除）。会話ではない
- VS Code 側（`%APPDATA%/Code/User/`、Insiders は `Code - Insiders`）: `workspaceStorage/<hash>/chatSessions/<id>.jsonl` は旧チャットの差分ログ（`kind` 0 = スナップショット `v`、1 = パス `k` への代入、2 = パス `k` への追加。`v.requests[]` に `message`・`response`・`modelId`・`timestamp`（ミリ秒）・`agent`）。古い形式の `<id>.json`（全体スナップショット。手元の最新は 2026-02）と `globalStorage/emptyWindowChatSessions/` もある。`workspaceStorage/<hash>/GitHub.copilot-chat/transcripts/<id>.jsonl` は `events.jsonl` と同じ形の薄い記録（`session.start` に `vscodeVersion`、`producer` は `copilot-agent`）、`debug-logs/<id>/main.jsonl`。ワークスペースとの対応は `workspace.json`。`~/.copilot/session-state` の VS Code セッションと `chatSessions` の ID は重ならなかった（別系統）
- **秘密情報**: `~/.copilot/config.json`（アカウント・信頼済みフォルダー。プレーン JSON として読めなかった）、`mcp-config.json`（MCP の env）、`ide/`（IDE 連携のロック）、`globalStorage/github.copilot-chat/` は開かない。`events.jsonl` の `hook.start.data.input`・`system.message`・`instruction.update` にはプロンプトや指示の本文がそのまま入る
- 上書き: `COPILOT_HOME`（state 一式）、`--log-dir`（プロセスログだけ）、`COPILOT_CACHE_HOME`（ダウンロード済み CLI。会話とは無関係）

参照: <https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-config-dir-reference>、`copilot help config`（「Files and directories」）、`copilot help environment`、手元の実データ（構造のみ）

### 02〜05 への反映

- 00「主要な決定事項」: agent は `copilot` 1 つ。`nested_agents_md`・`scoped_rules` は作らない。`agent_sessions` と `notify` を作る。ログは `session-state` を主にする
- 03: 作る scenario・登録イベント・出力・PID の扱いを確定
- 04: 登録先は共有ファイル `.github/hooks/agent-tooling.json`（Cursor と同じマージ方式）と `~/.copilot/hooks/agent-tooling.json`（`--global`）
- 05: 1 アダプタ `copilot`、主ソースは `session-state`、VS Code の `chatSessions` は別 TODO

## 進め方

- **実行主体**: メインエージェント。公式ドキュメントは `github-copilot-docs`・`vscode-copilot-docs`・`copilot-cli-docs`・`github-copilot-observability-docs`、それで足りないものは `web-lookup`（grep.app で実在の `.github/hooks/*.json` も探す）。手元の実データ確認は `ls`・`head` で構造だけ見る。
- **TODO化**: hooks とログで 2 項目。両方の要約を書き、02〜05 と 00 の「主要な決定事項」を更新してから完了。
