---
type: Plan Step
---

# Step 3: 対応の範囲を決め、サブモジュールのプランを書く

> [02-research-grok-cli.md](02-research-grok-cli.md) の結果を使う。

## やること

調査の結果から、下の表でどこまで対応するかを決め、ユーザーに確かめる。決まったものだけ、各サブモジュールの `plans/` に実装プランを書く。Step 4 の内容も確定させる。

| 調査の結果                                    | 対応                                                                                                      |
| --------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| 旧プランで `grok` が使えない                  | `grok` への対応は足さない。害を無くすこと（二重の実行の対策）と、`skills/` の作成済みのプランだけで終える |
| 使えるが、使う予定が無い                      | 上に加えて、知識スキル（B）だけを足す                                                                     |
| 使え、日常で使う                              | B〜D を行う。E は、`-p` で使用量の上限と保護を表せて、定額の枠で動くときだけ                              |
| 旧 CLI の終了日が出た、または自動で切り替わる | 使う予定に関わらず B〜D を行い、旧 CLI の部分を消す時期を決める                                           |

## 読むべきファイル・実行推奨Grep

各プランを書くときの出発点。行番号は変わるので、名前で探す。

**B: `skills/`（優先度: 高）**

- 読む: `maintenance/docs/claude-code-first-skills.md` — ほかのツールの知識スキルの置き方
- 参考: `cursor-docs`・`cursor-cli-docs`・`cursor-logs` — `grok-docs`・`grok-cli-docs`・`grok-logs` のもと。`cursor-docs` の索引を分け合えるなら、`grok-docs` は作らない
- 読む: `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — 取得の対象に足す

**C: `tools/`（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/hooks/agents.py` の `AgentSpec`、`hooks/registrars.py`、`catalog/__init__.py` — 登録するファイルと入力の形。`.grok/hooks/*.json` は 1 ファイルに決まらないので、skill-tools 専用の名前のファイルに書くのが候補
- 読む: `tools/skill-tools/docs/hooks.md` — `/hooks-trust` の案内を足す所
- 読む: `tools/coding-agent/agents-rules/agents_rules/targets.py` — `grok` は `AGENTS.md` を読むので、おそらく不要
- 読む: `tools/coding-agent/ai-usage/ai_usage_core/collectors/cursor.py` — Windows だけで動く。`grok` の費用は記録の `costUsdTicks` から取れる見込みなので、画面の読み取りは足さない

- 読む: `tools/interactive-cli-wrapper/README.md`、`tools/_plugin/my-tools/skills/interactive-cli-wrapper/`（`SKILL.md`・`cursor-agent.md`） — 本体は変えずに済む。`agent` を対話で起動する前提なので、自動で切り替わるなら直す

**D: `agent-compat/`（優先度: 高）**

- 読む: `agent-compat/hooks/agent-hook-kit/AGENTS.md` の「ツールを足す手順」、`build/builder.py` の `CURSOR_GUARD`、`registration.py`
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md` と、cursor に対応する 4 つのシナリオ（`agent_sessions`・`protect_generated`・`nested_agents_md`・`scoped_rules`）
- 読む: `agent-compat/logs/agent-logs/AGENTS.md` の「アダプタを足す・直す手順」、`agent-compat/sessions/agent-live/AGENTS.md`
- 読む: `agent-compat/docs/differences/index.md`・`cursor.md`、`formats/cursor/`

**ツール名の一覧（`grok` を足すときだけ。小さいので B・D に添えるか、Step 4 に入れる）**

- 読む: `infra/agent-log-archive/scripts/upload.py` の `TOOLS` — ログを足すなら要る
- 読む: `site/skills-site/scripts/source-registry.mjs` — ツール名の対応表

**E: `workflow/`（優先度: 中）**

- 読む: `workflow/agentflow/src/agentflow/cores/AGENTS.md` の「コアを足す手順」
- 読む: `cores/copilot_cli/core.py`・`cores/agy/core.py` — 手元の CLI を包むコアの手本。`cores/cursor` は SDK なので手本にならない

## 触るファイル

### 新規

- 決まったものだけ: `skills/plans/`・`tools/plans/`・`agent-compat/plans/`・`workflow/plans/` のプラン

### 変更

- このフォルダの [00-overview.md](00-overview.md)（順序の表）と [04-registry-and-docs.md](04-registry-and-docs.md)

## 決定事項・注意点／落とし穴

| 決定                                                                               | 理由                                                                                                             |
| ---------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| 二重の実行が確かめられたら、`grok` の対応を足さない場合でも対策のプランを書く      | 今の Claude Code 用のフックが、`grok` で開いただけで動く。通知やセッションの記録が、Claude Code のものとして残る |
| 対策は、成果物の先頭の判定に `grok` を足すのを第一の候補にする                     | 利用者の `~/.grok/config.toml`（`[compat.claude] hooks = false`）に頼ると、端末ごとの設定が要る                  |
| 判定を足すなら、`grok` 用のフックを配れるまで「`grok` ではフックが動かない」と書く | 保護のフック（`protect_generated`）も動かなくなる。黙って外れるのが一番危ない                                    |
| `skill-tools` を先に、`agent-hook-kit` を後にする                                  | キットの手順が、置く側の対応を先に求めている。ラフの順序（`agent-compat` が先）は逆だった                        |
| 判定は `GROK_HOOK_EVENT` の有無だけで行う（仮。Step 2 の観点 3 で確かめる）        | この変数はフックのプロセスに渡される。`CLAUDECODE` も条件にすると、Claude Code から起動した `grok` で二重に動く  |

- `grok` は `.cursor/hooks.json` も読む。`.grok/hooks/` にも置くと、Agents Window 用と `grok` 用が両方動く。Cursor 用の成果物にも判定が要る。
- 進行中のプランとの重なり: `agent-compat/plans/agent-logs-remote`（ログの読み取り先）と `tools/plans/skill-tools-1-0`（1.0 の契約）。書く前に状態を確かめ、触るファイルが重なるなら後にする。
- 範囲の決定は、目的を変えるものなので、必ずユーザーに確かめてから進める。

## 計画との差分

- 決定は「対策だけ」（[00-overview.md](00-overview.md) の「ユーザーへの確認事項と回答」）。書いたのは `agent-compat/plans/grok-hook-guard.md` だけで、B〜E は書かない。
- Cursor 用の成果物には判定を足さない。`grok` の既定では Cursor 形式のフックが動かず、`.grok/hooks/` も置かないため。

## ルール更新ポイント

- なし（各プランで決める）。

## 作業単位

- [x] 範囲の決定を、概要の「主要な決定事項」と「ユーザーへの確認事項と回答」に書く
- [x] サブモジュールのプランを書き、それぞれレビューを受ける
- [x] Step 4 を確定させる

## 進め方

- **実行主体**: メインエージェント。プランのレビューはサブエージェントに 1 回ずつ頼む。
