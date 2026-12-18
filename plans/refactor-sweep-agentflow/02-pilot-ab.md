---
type: Plan Step
status: ready
---

# Step 2: 同じチャンクを Claude と Codex で流す（パイロット）

## やること

- 小さいチャンクを 1 つ選び、`sonnet` と `terra` で別々の worktree（slug を `pilot-claude`・`pilot-codex`）に同じ目標文で流す。
- 2 つの差分・記録を比べ、良いほうを取り込み、もう片方は捨てる（findings は両方書く）。
- 開始前の `just analyze` のカテゴリ別件数（基準値）を `progress/02-pilot.md` に記録する。
- 結果から、Step 3 以降で使う**目標文のテンプレート**と **1 実行の上限**（指摘件数・ファイル数・`--max-iterations`・`limits.codex`）の初版を決め、このファイルと後続 STEP に書く。16 件では上限の上側は分からないので、Step 3 の最初の 2 実行（約 30 件）の結果で見直す。

## 読むべきファイル・実行推奨Grep

**チャンクを選ぶため（優先度: 高）**

- 読む: `temp/static-analysis/report.json` を `path` が `workflow/automation/` の ruff の機械的な指摘（2026-12-18 時点で 16 件: B008 6・B905 3・PERF401 3・SIM115 2・SIM105 1・B904 1）で絞る。`tools/textgraph/` は機械的な指摘が 4 件しかなく、上限を決める材料にならないので使わない
- 読む: 選んだパッケージのテスト（`tests/`）の有無と実行時間

**目標文の書き方を確認するため（優先度: 高）**

- 読む: `workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md` — 目標文の書き方（「既存のテストが通ること」と書かない、やらないことを書く）
- 読む: `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md` の「結果を読む」 — `stop_reason` ごとの対応

## 触るファイル

### 変更

- 選んだチャンクのファイル（取り込んだ側だけ）
- `workflow/agentflow/dogfood/findings/<run_id>.md` ×2（新規）
- `plans/refactor-sweep-agentflow/progress/02-pilot.md`（新規） — 2 実行の比較の数値
- `plans/refactor-sweep-agentflow/03-*.md` 以降 — 決めたテンプレートと上限を反映

## 決定事項・注意点／落とし穴

| 決定                                                                                                             | 理由                                     |
| ---------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| パイロットは ruff の機械的な指摘（simplification・bug-risk）だけにし、complexity は入れない                      | 正解がほぼ一意で、2 つの差分を比べやすい |
| 2 実行は同じ `--base` から作り、どちらかを取り込むまでもう片方の cleanup はしない                                | 比べる前に消さない                       |
| 比べる項目: 対象の指摘の解消数、余計な変更の有無、検証の最終結果、反復数、トークン、所要時間、todo.json の分け方 | 概要の「比べる指標」と同じ               |

- 目標文のテンプレートに入れるもの（初版）: 作業の対象表（`path:line rule メッセージ`。report.json のパスはアンブレラからの相対なので、先頭のリポジトリ名を外して worktree のルートからの相対にする）、各ルールの直し方の 1 行、変えてはいけないもの（公開している名前・振る舞い・テスト・SKILL.md・`# noqa` の追加）、終わりの条件（表の全行を直した、または直せない理由を NEXT.md に書いた）。反復数を比べるので、タスクの切り方（例: 1 ファイル = 1 タスク）も目標文で指定する（Step 08 の確認で、同じ目標が 1 タスクにも 2 タスクにも切られた。[findings](../../workflow/agentflow/dogfood/findings/20261218T052806Z-todo_runner-ced6.md)）。
- Codex はシェルを持つ（読み取りに限るよう指示される）。Claude との差が出たら findings の「共通層・コア」に書く。
- 2 つの実行を同時に走らせてよい（別 worktree）。ただし同じリポジトリのブランチ操作が重なるので、`start` の起動は 1 本ずつずらす。

## ルール更新ポイント

- なし（テンプレートと上限は後続 STEP のプラン本文に書く。スキルへの反映は Step 99）

## 進め方

- **実行主体**: 選定・目標文・比較・取り込みはメインのエージェント。書き換えは agentflow（2 実行）。
- **TODO化**: 「チャンク選定と目標文」「2 実行の起動と記録」「比較と取り込み・findings」「テンプレートと上限を後続 STEP に反映」の 4 項目。
