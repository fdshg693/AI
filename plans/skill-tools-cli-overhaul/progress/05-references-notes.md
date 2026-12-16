# Step 5 実装メモ

## 書き換えたもの

- tools: `_plugin/my-tools/skills/skill-tools-cli/{SKILL.md,README.md}`（SKILL.md は `meta.version` 1.2.24 → 1.3.0。冒頭に「0.18.0 以降が前提・フラグの正本は `--help`」を 1 段落、旧名廃止の 1 行は削除、FB 節を `feedback add --kind/--title/--text` に）、`.gitignore` のコメント
- agent-compat / skills / site / infra / templates / mcps / workflow: `.gitignore` の `fb/` のコメント。agent-compat は `--mode link` のコメント、workflow は `README.md`・`agentflow/AGENTS.md` の `tools install`・`skills install`
- アンブレラ: `README.md`・`skill-tools.example.yaml`・`.gitignore`・`registry/repo-tools.yaml`（コメント）・`docs/integrations/cli-tools.md`・`maintenance/docs/{skill-tools-contract,tool-companion-skills,tool-conventions,skill-tool-relations,skill-risk-maintenance,tools-directory-layout,repo-tools-config}.md`・`maintenance/plugin/agents/skill-search.md`・`maintenance/plugin/skills/{meta,discovering-skills,skill-dogfooding}`（各 `meta.version` +1）・`record_dogfood.py`・`rank_skill_risk.py`（docstring）・`maintenance/skill-risk/dogfood.yaml`
- `maintenance/docs/tool-companion-skills.md` の見出しを「使い方フィードバック（`skill-tools feedback`）」にし、アンカー `#使い方フィードバックskill-tools-feedback` へ telemetry プラン 00・04・05 のリンクを張り替えた
- `plans/skill-tools-telemetry/{00,04,05}`: `--fb`→`feedback add`、`--fb-title`→`--title`、`docs/commands.md`→各パーサーの `description`/`epilog`、旧モジュール名→`cli/feedback_cmd.py`・`cli/skills_*.py`

## 書き換えなかったもの

- 生成物: `tools/_plugin/my-tools/skills/CATALOG.md`・`.claude-plugin/skill-catalog.json`・`maintenance/docs/index.md`・ルートの `repo-tools.yaml`（pre-commit が再生成）
- 履歴: `docs/log.md`、各 CHANGELOG の過去の版
- 一般語・別ツール: `skill-group` の `list-skills.py`、`my-agents list-tools`、`tav-cli` の `commands.md`、外部ドキュメントの `llms*.txt` の `commands.md`、`record_dogfood.py` 自身の `--fb` フラグ
- `tools/skill-tools/` 内（テストの docstring 2 件 `test_fb.py`・`test_report.py` に旧名が残る）。Step2 の範囲で、直すと skill-tools の版が上がるので本ステップでは触らない
- `plans/skill-tools-telemetry/00-overview.md` の `depends_on` コメント（移行前後の名前を説明する文なので旧名のまま）

## 完了記録

- 範囲: Step1〜5 すべて完了。
- 検証: 旧コマンド名・`skill-tools --fb`・`--fb-*`・`skill-tools/docs/commands.md` の Grep が、上の「書き換えなかったもの」を除き 0 件。`lint_plans.py` 通過。コミット時の pre-commit（カタログ再生成・版検査）通過。
- 計画との差分: 05 の「実行中に判明した変更」のとおり（対象の追加のみ）。
- 後片付け: `plans/skill-tools-telemetry` が本プランに `depends_on` しているため、プランフォルダの削除は telemetry 側の完了まで保留する。
