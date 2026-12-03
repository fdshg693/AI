---
type: Rough Plan
status: drafting
---

# 元の依頼（2026-12-02）

wrapper の codex / cline コアで動かした実行は、`session_id` からエージェントの全文の記録（思考・ツール呼び出し・結果）をたどれない。今はあとで直すことにし、メモだけ残す。

きっかけは [wrapper-dogfooding](../../wrapper-dogfooding/00-overview.md) の検討。そこでは claude コアだけで回し、全文は `agent-logs show claude:<session_id>` に任せ、codex・cline は wrapper の `events.jsonl`（Step1 で作る表示用の要約）だけに頼ることにした。

---

# 現状（2026-12-02 に確認）

| コア   | `agent.jsonl` の `session_id` | ネイティブの記録                                                                                   | `agent-logs show`                     |
| ------ | ----------------------------- | -------------------------------------------------------------------------------------------------- | ------------------------------------- |
| claude | SDK のセッション ID           | `~/.claude/projects/<cwd 由来>/<session_id>.jsonl` に残る（`setting_sources=[]` でも）             | 読める（例: `037cf84b`）              |
| codex  | null                          | 残らない。`thread_start(..., ephemeral=True)`（`cores/codex/core.py`）で rollout を書かない        | 引けない（ID が無い）                 |
| cline  | ブリッジが返す `sessionId`    | 見つからない。`@cline/agents` をブリッジの中で直接動かしていて、Cline 本体のログ置き場に書かれない | `session not found`（例: `9b69ac0a`） |

---

# 案（未検討）

## codex

- `ephemeral=False` にして rollout（`~/.codex/sessions/.../rollout-*.jsonl`）を残し、thread ID を `session_id` に入れる
  - 気になる点: ephemeral にした理由（ユーザーの履歴を汚さない・再現性）を確かめる。`cores/codex/AGENTS.md` と導入時のプランの経緯
  - `CODEX_HOME` を wrapper 専用の場所に向ければ、ユーザーの履歴と混ざらずに残せるかもしれない（認証の `codex login` が `CODEX_HOME` に依存するので要確認）
  - `agent-logs` の codex 対応は実データ未検証（`agent-logs-cli` スキルの注記）。残せても読めるかは別に確かめる
- 別案: rollout は残さず、app-server の通知（item/completed など）を wrapper 側で全部記録する

## cline

- ブリッジ（`cores/cline/bridge/`）で SDK のイベントを全部 JSON Lines に書き出し、`logs/runs/<run_id>/` の下に置く
- SDK にセッションの永続化の設定があるか（`cline-sdk-docs` スキルで調べる）。あれば Cline 本体と同じ置き場に書かせて `agent-logs` で読めるか

## 共通

- どのコアでも「全文の記録」を wrapper の実行ディレクトリに置く方針にするか（コアのネイティブの記録に頼らない）。`events.jsonl` を要約から全文に格上げする案
  - 気になる点: 量、秘密情報（ツール結果にファイル内容が入る）、コアごとのイベントの粒度の違い
- `runs.py`（wrapper-dogfooding Step2）の「全文の開き方」の案内をコアごとに切り替える

---

# 未解決の疑問

1. codex の `ephemeral=True` を外してよいか。外すなら `CODEX_HOME` を分けるか
2. cline の SDK に、セッションをディスクに残す仕組みがあるか
3. ネイティブの記録に寄せるか（`agent-logs` で横断して読める）、wrapper の実行ディレクトリに寄せるか（コアによらず同じ形）
4. 着手のタイミング: wrapper-dogfooding を Codex・Cline でも回したくなったとき（それまでは claude だけで足りる）
