---
type: Plan Step
status: implementing-done
---

# Step 5: リポジトリ全体の旧コマンド名・commands.md 参照の更新

> [02-unify-subcommands.md](02-unify-subcommands.md)（新コマンド名）と [03-help-as-ssot.md](03-help-as-ssot.md)（commands.md 削除）が前提。Step4 とは独立なので、Step3 の直後に Step4 と並べて進めてよい。

## やること

`tools/skill-tools/` の外にある旧コマンド名（`list-skills`・`install-skills`・`sync-skills`・`adopt`・`list-tools`・`build-index`・`search`・`report`・`workflow`・`--fb`/`--fb-*`・`fb list/resolve` 等）と `docs/commands.md` への参照を、新しい名前・`--help`/`docs/cli-reference.md` へ書き換える。履歴（CHANGELOG の過去の版・`docs/log.md` の過去記録・`.claude/hooks/state/` のログ）は書き換えない。

## 読むべきファイル・実行推奨Grep

**書き換え対象を洗い出すため（優先度: 高）**

- Grep（アンブレラ全体、`node_modules`・`.venv`・`.git`・`temp`・`.claude/hooks/state` を除く）: `skill-tools (list-skills|install-skills|installed-skills|update-skills|sync-skills|remove-skills|adopt|list-tools|install-tools|build-index|search|report|workflow|fb)\b` と `skill-tools --fb` と `--fb-(kind|text|title)` と `skill-tools/docs/commands\.md`
- プラン作成時点で該当したファイル（実行時に再 Grep して確定する）: `README.md`・`skill-tools.example.yaml`・`docs/integrations/cli-tools.md`・`.gitignore`・`agent-compat/.gitignore`（コメント）・`maintenance/skill-risk/dogfood.yaml`・`workflow/README.md`・`workflow/agentflow/AGENTS.md`・`maintenance/plugin/skills/discovering-skills/patterns/repo-tool-building.md`・`plans/skill-tools-telemetry/00-overview.md`（本文）・`maintenance/docs/{skill-tools-contract,tool-companion-skills,tool-conventions,skill-tool-relations,skill-risk-maintenance,tools-directory-layout,hook-distribution,repo-layout,index}.md`・`maintenance/plugin/agents/skill-search.md`・`maintenance/plugin/skills/{meta,discovering-skills,skill-dogfooding}/…`・`maintenance/scripts/skill/query/rank_skill_risk.py`（docstring）・`tools/_plugin/my-tools/skills/skill-tools-cli/{SKILL.md,README.md}`・`tools/_plugin/my-tools/skills/task-tracker/{SKILL.md,PLAN.md}`・`skills/plugins/cc-knowledge/skills/writing-hooks/SKILL.md`・`agent-compat/hooks/agent-tooling/` の README・AGENTS.md・`hook_log.py`・`conftest.py`・各リポジトリの `.claude/skill-tools.hooks.example.yaml`（コメント）

**スキル本文を書き換える前に（優先度: 高）**

- 読む: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` 全体（331 行）— コマンド一覧の節を新体系で書き直す。`description` にもコマンド名が入っている
- 読む: `maintenance/docs/tool-companion-skills.md` の FB 節 — 全コンパニオンスキルが従う `skill-tools --fb` の書式の正本

## 触るファイル

### 変更

- 上の Grep で見つかったファイル全部（サブモジュールごとにコミットを分ける: tools・skills・agent-compat・他サブモジュール → アンブレラ本体 → ポインタ更新）
- SKILL.md を変えたスキルは `meta.version` を上げる（pre-commit の検査が要求する）
- `tools/_plugin/my-tools/skills/CATALOG.md`・`.claude-plugin/skill-catalog.json` — 生成物なので手で直さず、pre-commit（`skills-catalog-md`、アンブレラのポインタ更新時の `skill-catalog`）に任せる
- `plans/skill-tools-telemetry/00-overview.md`・`04-telemetry-client.md`・`05-skill-guidance.md` — 本文中の `--fb`・`fb list`・`docs/commands.md` を新名・新しい正本へ直し、下記の見出し変更で切れるアンカーを張り替える（依存先プランの本文への反映。概要の `depends_on` は本プラン作成時に設定済み）

## 決定事項・注意点／落とし穴

- **見出しの変更によるリンク切れ**: `maintenance/docs/tool-companion-skills.md` の見出し「使い方フィードバック（`skill-tools --fb`）」を変えると、アンカー `#使い方フィードバックskill-tools---fb` を参照しているリンクが切れる（telemetry プランの 00・04・05 など）。見出しを変える前に、アンカー文字列を Grep して参照元も同時に直す。
- 置換は機械的に一括でやらない。`search` や `report`・`workflow` は一般語として文中に現れるので、`skill-tools ` 前置のものだけを対象にし、1 件ずつ確認する。
- `skill-tools-cli` スキルはスキル公開サイトとマーケットプレイスで配布される。他プロジェクトで旧版 CLI を使っている利用者に新スキルが届くと齟齬が出るが、後方互換は求めない方針なので、スキル冒頭に「skill-tools 0.18.0 以降が前提」と 1 行書くだけにする。
- 他のエージェントが並行して同じ文書を編集していることがある。書き換え前に `git status`/`git diff` で未コミットの他者変更が無いか確認し、あればその行は避ける。

## ルール更新ポイント

- `maintenance/docs/tool-companion-skills.md`: コンパニオンスキルが書く FB 保存コマンドを `skill-tools feedback add <name> --kind … --text …` に改める（全スキルの書式の正本なので、各スキル本文より先に直す）。

## 進め方

- 洗い出しは Explore サブエージェントに「ファイル:行 と前後 1 行の一覧」で委任し、置換の採否と書き換えはメインが行う。TODO はサブモジュール単位（1 リポジトリ = 1 コミット）、最後にアンブレラでポインタ更新。完了後、Grep が履歴以外で 0 件になることを確認する。

## 実行中に判明した変更

- 洗い出しは Explore に委任せず、メインが Grep で直接行った（件数が少なかった）。結果と採否は [progress/05-references-notes.md](progress/05-references-notes.md)。
- 計画に無かった対象として、各サブモジュールの `.gitignore` の `fb/` のコメント（`--fb`）と、`plans/skill-tools-telemetry` 本文の旧モジュール名（`cli/fb_cmd.py`・`cli/skills.py`）も張り替えた。
