---
type: Plan Step
status: done
---

# Step 5: agent-logs に Copilot アダプタを足す

> [00-overview.md](00-overview.md) の続き。02 の `copilot-logs` に依存する。03 とは独立。

## やること

`logs/agent-logs/AGENTS.md` の「アダプタを足す・直す手順」どおりに `agent_logs/adapters/copilot.py` を書き、`$COPILOT_HOME/session-state/<id>/`（Copilot CLI と VS Code の Copilot ハーネスの両方）の会話を `Session`/`Event` に正規化する。VS Code の旧チャット（`chatSessions`）は別 TODO にする。架空のフィクスチャとテストを足し、実機で `sources`・`sessions`・`stats` を流して件数・警告・所要時間を確かめる。

## 読むべきファイル

- 約束と手順（必読）: `agent-compat/logs/agent-logs/AGENTS.md`
- 契約: `agent_logs/adapters/base.py`、`agent_logs/model.py`
- 似た形の手本: VS Code 系の保存（`workspaceStorage`・`state.vscdb`）は `adapters/cursor.py`、JSONL のセッション単位は `adapters/codex.py`
- 共通部品: `paths.py`（`AGENT_LOGS_HOME`・`AGENT_LOGS_APPDATA`・Junction を辿らない走査）、`readers.py`（JSONL・読み取り専用 SQLite）、`timeutil.py`
- テストの手本: `tests/test_cursor.py`・`tests/test_codex.py`、`tests/conftest.py` の `fixture_home`

## 触るファイル

- 新規: `agent_logs/adapters/copilot.py`
- 変更: `agent_logs/adapters/__init__.py`（登録）、必要なら `paths.py`（Copilot 固有の環境変数）
- 変更: `tests/conftest.py`（`_CLEARED` に `COPILOT_HOME` と Copilot 用の上書き変数を足す。足さないとテストが実データを読む）
- 変更: `logs/agent-logs/pyproject.toml`（`description` の対象ツール列挙）
- 新規: `tests/fixtures/copilot/home/.copilot/session-state/<id>/{events.jsonl,workspace.yaml}`（CLI 1 件・VS Code 1 件・`events.jsonl` の無いもの 1 件）、別 TODO で `tests/fixtures/copilot/appdata/Code/User/workspaceStorage/<hash>/{workspace.json,chatSessions/<id>.jsonl}`
- 新規: `tests/test_copilot.py`
- 変更: `logs/agent-logs/README.md`（対象一覧、「対象の場所と上書き」）

## 決定事項・注意点

- **1 アダプタ（tool 名 `copilot`）。** `workspace.yaml` の `client_name`（`github/cli`＝CLI、`sdk` かつ `vscode.metadata.json` あり＝VS Code）をホストとして `Session.source`（`model.py:33`）に載せる。
- **主ソースは `session-state/<id>/events.jsonl`**（1 行 `{type, data, id, timestamp, parentId}`）。セッション ID・開始時刻・モデル・cwd は `session.start`（`data.sessionId`・`startTime`・`selectedModel`・`context.cwd`）、cwd・ブランチの更新は `session.context_changed`、`workspace.yaml` は `cwd`・`git_root`・`branch`・`name`・`created_at`/`updated_at` の補完に使う（実行時の依存は足さない約束なので PyYAML は使わず、トップレベルのフラットな `key: value` だけを自前で読む。それ以外の行は無視）。`user.message`・`assistant.message`・`tool.execution_start`/`complete` を Event に、トークンは `session.shutdown.data.modelMetrics[<model>].usage`（`inputTokens`・`outputTokens`・`cacheReadTokens`・`cacheWriteTokens`・`reasoningTokens`）をモデルごとに足すのを主にし、`session.shutdown` が無いとき（使用中・異常終了）だけ `session.usage_record.data.usage` の合計を使う（両方を足すと二重）。`hook.*`・`system.message`・`instruction.update` は Event にしない。
- `events.jsonl` の無いディレクトリ（始めただけのセッション）は `workspace.yaml` だけで Session にするか捨てるかを決めて README に書く（推奨: 捨てる）。
- `session-store.db` は索引（生成物）なので読まない。`logs/process-*.log` も会話ではないので読まない。
- **VS Code の旧チャット（別 TODO、後回し可）**: `%APPDATA%/Code{, - Insiders}/User/workspaceStorage/<hash>/chatSessions/<id>.jsonl` は差分ログ（`kind` 0 = スナップショット `v`、1 = パス `k` への代入、2 = パス `k` への追加）で、再生して `v.requests[]`（`message`・`response`・`modelId`・`timestamp`）を取り出す。古い `<id>.json`（全体スナップショット）と `globalStorage/emptyWindowChatSessions/` も同じ形。ワークスペースとの対応は `workspace.json`。`Code`・`Code - Insiders` だけを見る（Cursor のアダプタと二重に数えない）。`GitHub.copilot-chat/transcripts/` は中身が薄いので読まない。
- **秘密情報**: `config.json`（アカウント・信頼済みフォルダー）・`mcp-config.json`・`ide/`・`globalStorage/github.copilot-chat/` を開かないことを docstring に書き、偽の値をフィクスチャに入れてテストで出ないことを確かめる。`events.jsonl` の `hook.start.data.input`・`system.message` は本文を含むので Event にしない。
- 上書きは Codex（`codex.py:5`）に倣う: `AGENT_LOGS_COPILOT_DIR` > `COPILOT_HOME`。`AGENT_LOGS_HOME` が設定されていれば `COPILOT_HOME` は無視する。
- 使用中のセッション（`inuse.<pid>.lock` がある）は `events.jsonl` の最後の行が書きかけのことがある。最後の行の JSON が壊れていても警告を出さずに捨てる（途中の行の破損は `self.warn`）。
- 取れない値（トークン・モデル）は `None`。1 ファイルの失敗は `self.warn` して続ける。
- 実機（`~/.copilot/session-state` と VS Code の `workspaceStorage`）で `sources`・`sessions`・`stats` を流して件数・警告・所要時間を確かめる。

## ルール更新ポイント

- `logs/agent-logs/README.md` の対象一覧から「GitHub Copilot は未対応」を消す（このステップ）。
- 使い方スキル `agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md` の対象ツール一覧（06 でまとめて）。

## 実行中に判明した変更

- 02 実施時（2026-12-04）: `session.usage_record` は VS Code のセッションに 1 件も無く、CLI でも出ないセッションがあった。全セッションにあった `session.shutdown.modelMetrics` を主、`usage_record` を補に入れ替えた（「決定事項・注意点」のトークンの行）。根拠は `copilot-logs` の「トークンの数え方」。
- 05 実施時（2026-12-04）: 実データで `inputTokens` が `cacheReadTokens`・`cacheWriteTokens` を含むと分かった（`modelMetrics.tokenDetails.input` と差し引いた値が一致）。`tokens_in` は両方を差し引く。知識スキル `copilot-logs` の「トークンの数え方」に先に追記した。`outputTokens` と `reasoningTokens` の関係、複数の `session.shutdown`（再開時）の意味は未確認で、アダプタは最後の `session.shutdown` を使う。
- 05 実施時: `Session.source` は `cli`・`vscode`（それ以外の `client_name` はそのまま）。`events.jsonl` の無いディレクトリは捨てる（README に記載）。`usage_record` の `cost` は USD ではないので `cost` は `None`。
- 実機確認（2026-12-04）: `sources`・`sessions`・`stats`・`export` で 20 セッション（CLI 12・VS Code 8）、警告 0、各 0.5 秒前後。CLI の `tokens_in` が `tokenDetails.input` と一致。
- VS Code の旧チャット（`chatSessions`）は後回しにした（未実装。README に「未対応」と記載）。

## 進め方

- **実行主体**: メインエージェント、または 03 と並行するならサブエージェント（フィクスチャ作成まで委任し、秘密情報の扱いはメインが確認）。
- **TODO化**: `session-state` のアダプタ＋フィクスチャ＋テストで 1 TODO、実機確認と README で 1 TODO、VS Code の `chatSessions`（後回し可）で 1 TODO。`agent-compat` でコミット。
