---
type: Plan Step
status: done
---

# Step 3: agent-tooling に Copilot アダプタを足す

> [00-overview.md](00-overview.md) の続き。02 の `copilot-hooks` に依存する。作る scenario は 01 の結果で `agent_sessions` と `notify` に確定した。

## やること

`agent_tooling/hooks/AGENTS.md` の「エージェントを足す」手順どおりに、agent `copilot` を足す。`agent_sessions` と `notify` のアダプタを書き、`hook.yaml`・`ENTRIES`・`REGISTRATION_KEYS` に登録して生成物を作り、テストを足す。`nested_agents_md`・`scoped_rules` は作らない（Copilot が `AGENTS.md`・`.claude/rules/` を自分で読む）。

## 読むべきファイル

- 手順と契約（必読）: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（エージェントを足す・hook.yaml・ビルド契約）
- 1 artifact がペイロードで分岐する手本: `adapters/antigravity/agent_sessions.py`・`notify.py`（疑似開始・疑似終了・常に JSON を出す）、`adapters/cursor/agent_sessions.py`（注入のある型は `cursor/nested_agents_md.py`）
- 登録: `hooks/build/build.py`（`ENTRIES`・`REGISTRATION_KEYS`）、`scenarios/agent_sessions/hook.yaml`
- テスト: `tests/test_agent_session_adapters.py`・`test_notify_adapters.py`・`test_adapters.py`・`test_builder.py`
- Grep: `rg -n '"antigravity"' agent-compat/hooks/agent-tooling` で agent 名の列挙箇所を洗う（`core/sessions.py` の agent 名の検証など）

## 触るファイル

- 新規: `agent_tooling/adapters/copilot/__init__.py`・`agent_sessions.py`・`notify.py`
- 変更: `agent_tooling/hooks/scenarios/<id>/hook.yaml`（`agents.copilot`）
- 変更: `agent_tooling/hooks/build/build.py`（`AGENTS` タプル（37 行目。無いと `ENTRIES` の検証で弾かれる）、`ENTRIES`、`REGISTRATION_KEYS["copilot"]`）
- 変更: `agent_tooling/sessions_cli.py`（`KNOWN_AGENTS`、26 行目）、必要なら `core/sessions.py`
- 変更（notify の macOS ヘルパー一式。前例は Antigravity のコミット b0b59ea・7c71709）: `hooks/agent-tooling/justfile`（`notify-helper-mac` の case）、`agent_tooling/notify/__init__.py`・`macos.py`・`AGENTS.md`
- 生成: `agent_tooling/hooks/generated/copilot/*.py`、`generated/catalog.json`（ほかの `generated/*/notify.py` の再生成差分も出る）
- 変更: `tests/` の上記テストに copilot のケース。agent 名や件数を固定しているもの（`test_builder.py:68` の `len(ENTRIES) == 32`、`test_agent_session_adapters.py:239` の agent のタプル）も更新
- 変更: `agent-compat/docs/differences/copilot.md`（「フック」節の「未確認」を 02 の `copilot-hooks` を根拠に埋める）
- 変更: `maintenance/docs/hook-distribution.md`（29 行目の対象エージェント一覧、74 行目の `notify-helper-mac` の agent 一覧。アンブレラ側のコミット）

## 決定事項・注意点

- **登録イベントは camelCase 名にする**（`sessionStart` など）。camelCase のペイロード（`sessionId`・数値ミリ秒の `timestamp`・`cwd`・`toolName`・`toolArgs`）を正とし、PascalCase 名で登録されても動くよう snake_case（`session_id`・`hook_event_name`）も受ける。どちらでもないペイロードは何もしない。
- **`agent_sessions`**: 開始＝`sessionStart`（`source` が `resume` でも開始扱い）、終了＝`sessionEnd`。サブエージェント内のイベント（`agentId` か `parentAgentId` がある）は記録しない（親セッションだけを 1 件として数える。サブエージェントは `subagentStart` で来る想定だが、`sessionStart` に `agentId` が付いて来る場合も同じく無視する）。CWD 変更イベントは無い（`cwd` は開始時の値）。PID は取れない（Copilot の PID の環境変数は無く、`ppid` は呼び出しごとのシェル）→ `pid_source` は既存の「不明」扱いで TTL に任せる。
- **`notify`**（macOS 限定・既存どおり）: 出す＝`notification`（matcher `permission_prompt|elicitation_dialog|agent_idle`。非同期・fire-and-forget）/ `agentStop`（ターン終了。本文は `transcriptPath` の `events.jsonl` の最後の `assistant.message`）。消す＝`userPromptSubmitted` / `postToolUse` / `sessionEnd`。サブエージェント（`agentId` か `parentAgentId` がある）のイベントは無視し、identifier は `sessionId`。`notification` は cloud agent では発火しない。VS Code の Copilot ハーネスで `notification` が来るかは実機で確かめる。
- **出力**: どのイベントでも stdout は空か `{}` だけにし、**常に exit 0**。`preToolUse` は非 0 で拒否になる（fail-closed）ので登録しない。`agentStop` で `decision` を返さない（`block` は次のターンを強制する）。テストで stdout と exit code を固定する。
- **Windows**: 登録は `command`（PowerShell と bash の両方に使われる）で `python "<path>"` を呼ぶ形が実機で動いた。コマンド文字列は 04 の installer が組み立て、`hook.yaml` には書かない。
- **`.claude/settings.json` との関係**: Copilot はリポジトリの `.claude/settings.json` の Claude 用フックも読む。アンブレラの `command`+`args` 形式はいまの Copilot では走らないので、Claude 用アダプタに「Copilot から呼ばれたら何もしない」判定は足さない。ただし `agent_tooling/hooks/AGENTS.md` の「各ツール固有の注意」に、文字列の `command` で Claude 用フックを登録すると Copilot でも（`agent: claude` として）走ることを書く。
- `REGISTRATION_KEYS["copilot"]` は `event`・`matcher`・`timeout`（Copilot は `timeout` を `timeoutSec` の別名として読むので、installer は変換せずそのまま entry に写す）。skill-tools 側の `catalog.py` も同じキーと agent 名を受け付ける必要がある。**コミット順**: 04 の前段（`catalog.py` の `AGENTS`・`_REGISTRATION_KEYS`）を `tools` にコミット・push してから、この 03 の生成物を `agent-compat` にコミットする（逆順だとローカルの `just hooks-update`・`sub-agent-hooks-update` も、GitHub ソースの skill-tools も、知らない agent でカタログ全体を拒否して止まる）。
- 生成物は手で直さない。`generate` → `generate-check` → `test`。実機確認は、03 の時点では手書きの `.github/hooks/agent-tooling.json`（gitignore 済みの手元専用）で `copilot --trust-folder -p` を流し、レジストリのエントリ作成・削除と、サブディレクトリから起動したときの `cwd` の効き方を確かめる（installer 経由の確認は 04 の完了時）。手元は Windows なので、`notify` は「何もせず exit 0」しか確かめられない（macOS の表示は未確認として残す）。

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/AGENTS.md`・`README.md`: 対象ツール一覧に Copilot
- `agent_tooling/hooks/AGENTS.md`: 「許可キー」「各ツール固有の注意」「agent_sessions」「notify」「テスト」に Copilot の行
- `agent_tooling/hooks/REFERENCES.md`: 「アダプタが無いのは Cline と GitHub Copilot」を「Cline」だけに、「Hooks 専用の作成スキルがあるのは Claude Code と Codex だけ」に Copilot（`copilot-hooks`）を足す
- `agent_tooling/notify/AGENTS.md`: 対応 agent に Copilot
- `maintenance/docs/hook-distribution.md`: 対象エージェント一覧と `notify-helper-mac` の agent 一覧
- `agent_tooling/adapters/README.md`: アダプタ一覧

## 実行中に判明した変更

03 実施時（2026-12-04）、Copilot CLI 1.0.120 の実機で採取したペイロードによる:

- **camelCase 名で登録するとペイロードにイベント名が入らない**（`notification` の `hook_event_name`、`permissionRequest` の `hookName` だけ例外）。共通モジュール `adapters/copilot/payload.py` を足し、イベント固有のフィールド（`source`・`reason`・`prompt`・`toolResult`・`stopReason` など）で判別する。PascalCase 名のペイロードも同じ関数で受ける。
- **PID は「不明」で固定した。** Windows では親が短命の `python.exe`（シム）になり、`find_agent_pid` はそれを `agent` として返す（すぐ stale になる）。`pid=0`・`pid_source: "unknown"` で登録し TTL に任せる。
- **`notify` の `notification` の matcher は `permission_prompt|elicitation_dialog`**（`agent_idle` は外した）。`agentStop` と同じターンで二重に出て、本文の無い方で置き換わりうるため。
- **消す処理は印のファイルがあるときだけ**（`userPromptSubmitted`・`postToolUse`。Antigravity と同じ方式）。`postToolUse` は同期で全ツール呼び出しに来るので、通知を出していないときにヘルパーを呼ばない。`sessionEnd` は常に消す。
- **サブエージェント**: サブエージェント内のイベントは `sessionId` がサブエージェントの ID。`agent_sessions` と、`notify` の `agentStop`・`userPromptSubmitted`・`sessionEnd` は無視する。`notify` の `notification`・`postToolUse` は `parentAgentId` に寄せる（サブエージェント内の許可待ちもユーザーの操作が要るため。プランの「無視する」から変更）。
- 登録の `timeout` は notify が 5（同期フック。アダプタがヘルパーを 2 秒で打ち切る）、agent_sessions は既定。
- 実機確認（Windows）: 手書きの `.github/hooks/agent-tooling.json` で、サブディレクトリから起動してもレジストリのエントリがセッション中に作られ終了で消え、全フックが `hook.end` で `success: true`。`--trust-folder` はサブディレクトリから起動するとリポジトリルートのフックを飛ばす（`COPILOT_ALLOW_ALL=true` で確認）。notify は Windows では何もせず exit 0（macOS の表示は未確認）。
- 新しい実測は `copilot-hooks` の `references/hooks.md` に追記した（`skills` サブモジュール）。
- `agent_tooling/notify/__init__.py`・`macos.py` は変更不要だった（agent 固有の分岐が無い）。

## 進め方

- **実行主体**: メインエージェント（05 と並行するならどちらかをサブエージェントへ委任）。
- **TODO化**: `agent_sessions`・`notify` で 1 TODO ずつ（アダプタ＋hook.yaml＋テスト）、最後にルール更新・差分ドキュメントで 1 TODO。生成物のコミットは 04 の前段が `tools` に入ってから。`agent-compat` でコミットし、`hook-distribution.md` はアンブレラでコミット。
