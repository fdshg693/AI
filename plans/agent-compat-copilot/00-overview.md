---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-copilot-hooks-and-logs.md](01-research-copilot-hooks-and-logs.md) — Copilot の hooks 契約とローカルログの所在・形式を調べる
- [x] [02-knowledge-skills.md](02-knowledge-skills.md) — 知識スキル `copilot-hooks`・`copilot-logs` を書く（`skills` サブモジュール）
- [x] [03-hook-adapters.md](03-hook-adapters.md) — agent-tooling に Copilot アダプタと生成物を足す
- [x] [04-skill-tools-installer.md](04-skill-tools-installer.md) — `skill-tools hooks install --agent copilot` を通す（`tools` サブモジュール）
- [x] [05-agent-logs-adapter.md](05-agent-logs-adapter.md) — agent-logs に Copilot アダプタを足す（VS Code の旧チャット `chatSessions` は後回し）
- [ ] [06-docs-and-rollout.md](06-docs-and-rollout.md) — 資料の更新とアンブレラへの導入

# agent-compat の GitHub Copilot 対応 実装プラン - 概要

## 要件

agent-compat は Codex・Cursor・Antigravity・Cline・Kilo Code にはフック（`hooks/agent-tooling/`）かログ読み取り（`logs/agent-logs/`）、あるいは両方で対応しているが、GitHub Copilot はどちらも未対応。資料（`docs/differences/copilot.md`・`formats/copilot/`）とスキル配布（`.github/plugin/marketplace.json`）は既にある。

- **フック**: Copilot（Copilot CLI・VS Code agent mode・Copilot cloud agent）向けに、既存 scenario（`agent_sessions`・`nested_agents_md`・`scoped_rules`・`notify`）のうち契約上できるものをアダプタとして足し、`skill-tools hooks install --agent copilot` で配置・登録できるようにする。
- **ログ**: `agent-logs` で Copilot のローカル会話ログ（Copilot CLI と VS Code の Copilot Chat）を `sources`・`sessions`・`search`・`stats`・`export` できるようにする。
- **資料**: 「未確認」になっている Copilot の hooks 節を事実で埋め、対象ツール一覧（README・AGENTS.md・REFERENCES.md）から「Copilot は未対応」を外す。

対象外: Copilot SDK の hooks、GitHub Enterprise の監査ログ・usage metrics（ローカルに無い）、Claude 専用フック（`stop_alert` ほか 12 本）の Copilot 版。

## 実装ステップ

1. [01-research-copilot-hooks-and-logs.md](01-research-copilot-hooks-and-logs.md) — Web と手元の実データで、hooks の登録場所・イベント・stdin/stdout 契約、ログの所在・レコード構造・秘密情報を調べる。結果で 03〜05 の本文を確定させる
2. [02-knowledge-skills.md](02-knowledge-skills.md) — 調査結果を正本の知識スキルにする（agent-compat の約束「仕様の正本は知識スキル」）
3. [03-hook-adapters.md](03-hook-adapters.md) — `adapters/copilot/`・`hook.yaml`・`build.py` の `ENTRIES`/`REGISTRATION_KEYS`・テスト・生成物
4. [04-skill-tools-installer.md](04-skill-tools-installer.md) — skill-tools の `AGENTS`・registrar・既定の配置先に copilot を足す
5. [05-agent-logs-adapter.md](05-agent-logs-adapter.md) — `agent_logs/adapters/copilot.py`・フィクスチャ・テスト・README
6. [06-docs-and-rollout.md](06-docs-and-rollout.md) — 相違点ドキュメント・formats サンプル・使い方スキル・アンブレラのフック選択

依存: 02 は 01 の後。03 と 05 は 02 の後で互いに独立（並行可）。**04 の前段（`catalog.py` の `AGENTS`・許可キーに copilot を足す）を `tools` にコミット・push してから、03 の生成物（copilot 入りの `catalog.json`）を `agent-compat` にコミットする**（skill-tools は知らない agent が 1 つでもあるとカタログ全体を拒否するため、逆順だと全エージェントの `hooks-update` が止まる。`catalog.py:172`）。04 の registrar 本体は 03 の後。06 は最後。

## 主要な決定事項

- **調査を先に切り出した（01 完了）。** 以下は 01 の調査結果に基づく。
- **agent は `copilot` 1 つ。** VS Code（Copilot ハーネス）・Copilot app・Copilot CLI は同じ hooks 書式・同じ読み込み場所を共有し、cloud agent は `.github/hooks/*.json` だけを読むサブセット。VS Code の旧 Local ハーネスは対象外。
- **登録先**: リポジトリは `.github/hooks/agent-tooling.json`（Cursor の `.cursor/hooks.json` と同じ `{version: 1, hooks: {<event>: [entry]}}` を共有ファイルとしてマージ）、ユーザーは `~/.copilot/hooks/agent-tooling.json`（`--global`。`COPILOT_HOME` には追従せず `~/.copilot` に固定）。`.claude/settings.json` には登録しない。プロジェクト範囲のコマンドは既存エージェントと同じくルート相対パスにし、entry に `cwd: "."`（リポジトリルート基準）を付けてサブディレクトリから起動しても解決させる（絶対パスにしない＝manifest のハッシュがマシンに依存しない）。
- **作る scenario は `agent_sessions` と `notify`。** `nested_agents_md`・`scoped_rules` は作らない（Copilot がネストした `AGENTS.md`・`CLAUDE.md` と `.claude/rules/**/*.md` を自分で読むため）。CWD 変更イベントは無いので `agent_sessions` は開始・終了だけ。PID は環境変数に無く、親もシェルなので `pid_source` は不明扱い（TTL に任せる）。`notify` は `notification` イベント（許可待ち・質問・アイドル）と `agentStop` で出す（macOS 限定なのは既存どおり）。
- **Copilot はリポジトリの `.claude/settings.json` の Claude 用フックも読む。** いまのアンブレラの書き方（`command: "python"` + `args`）では `args` が捨てられてスクリプトは走らない（失敗がログに残るだけ）。将来 `args` が通るようになると Claude 用フックが Copilot でも走る。03・06 で注意として書き、アダプタの判定に頼らない。
- **ログは `$COPILOT_HOME/session-state/<id>/` を主ソースにする**（`events.jsonl` + `workspace.yaml`。CLI と VS Code の Copilot ハーネスの両方。`client_name` でホストを区別）。VS Code の旧チャット（`workspaceStorage/*/chatSessions/*.jsonl` の差分ログ）は 05 の別 TODO（後回し可）。
- **ログは読み取り専用・外部送信なし・認証情報を開かない**（logs/agent-logs/AGENTS.md の約束をそのまま守る）。`config.json`・`mcp-config.json`・`ide/` は開かない。フィクスチャは架空の値だけ。
- **手元で動かせる。** Copilot CLI（1.0.120）と VS Code の実データがある。フック・ログとも実機で確かめる（`copilot --trust-folder -p ...` でリポジトリのフックが走る）。

## 変更/新規ファイル一覧

- `skills/plugins/ai-tools-knowledge/skills/copilot-hooks/SKILL.md`（新規、`skills` サブモジュール）
- `skills/plugins/ai-tools-knowledge/skills/copilot-logs/SKILL.md`（新規、`skills` サブモジュール）
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/copilot/`（新規）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/*/hook.yaml`（変更）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py`（変更）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/copilot/`・`catalog.json`（生成）
- `agent-compat/hooks/agent-tooling/tests/`（変更）
- `tools/skill-tools/skill_tools/hooks/catalog.py`・`registrars.py`・テスト・docs（変更、`tools` サブモジュール）
- `agent-compat/logs/agent-logs/agent_logs/adapters/copilot.py`・`adapters/__init__.py`（新規・変更）
- `agent-compat/logs/agent-logs/tests/fixtures/copilot/`・`tests/test_copilot.py`（新規）
- `agent-compat/docs/differences/copilot.md`・`index.md`、`agent-compat/formats/copilot/`（変更）
- 各 README・AGENTS.md・REFERENCES.md、`agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/`（変更）

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/AGENTS.md`・`README.md`（対象ツール一覧）と `agent_tooling/hooks/AGENTS.md`（「各ツール固有の注意」「agent_sessions」「notify」に Copilot の行）→ 03 で
- `agent_tooling/hooks/REFERENCES.md`（「GitHub Copilot」節・「専用スキルなし」・「アダプタが無いのは」の文。まとめて 03 で）
- `agent_tooling/adapters/README.md`（アダプタ一覧）・`agent_tooling/notify/AGENTS.md`（対応 agent）→ 03 で
- `maintenance/docs/hook-distribution.md`（29 行目の対象エージェント一覧、74 行目の `notify-helper-mac` の agent 一覧、配置先・登録ファイル）→ 03・04 で（確実に直す）
- `tools/skill-tools/docs/hooks.md`・`README.md`、`tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（agent 一覧）→ 04 で
- `agent-compat/logs/agent-logs/README.md` の対象一覧（「GitHub Copilot は未対応」を消す）と `pyproject.toml` の `description` → 05 で

## 進め方

- **実行主体**: メインエージェントが順に進める。01 の Web 調査は `github-copilot-docs`・`vscode-copilot-docs`・`copilot-cli-docs`・`github-copilot-observability-docs`・`web-lookup` を使う。03 と 05 は独立なので、02 完了後にサブエージェントへ片方を委任してもよい（採否はメイン）。
- **TODO化**: 1 ステップ = 1 TODO。コミットはサブモジュールごと（`skills` → `agent-compat` → `tools` → アンブレラのポインタ）に `committing` スキルで行う。
- 01 完了（調査結果で 03〜05 を書き直し済み）。プランレビュー（1 周）の指摘を反映済み（コミット順、登録ファイル名、プロジェクト範囲のコマンドと `cwd`、触るファイル・ルール更新ポイントの漏れ）。`snapshot/` 取得済み。02 完了。次は 04 の前段（`catalog.py`）と 05。
- 04 実装済み（`tools` にコミット）。次は 05。
- 03 実装済み（`agent-compat`・`skills`・アンブレラの `hook-distribution.md` は未コミット。`agent-compat` の生成物は 04 の前段を `tools` に push してからコミットする）。
- 05 実装済み（`session-state` のアダプタ・テスト・README。`chatSessions` は後回し。`skills` の `copilot-logs` にトークンの数え方を追記）。次は 06。
