---
type: Plan Step
---

# Step 2: スキルの必須の部品を宣言する

## やること

`SKILL.md` の `meta` に `needs_skills`（スキル名）と `needs_hooks`（hook id）を足す。どちらもカンマ区切りで、無ければ `none`。値の正しさを pre-commit と CI で検査し、該当するスキルに値を入れる。

判断基準: **それが無いと、`SKILL.md` の主な手順を最後まで終えられないものだけ**を書く。「詳しくは〜を参照」「〜の場合は別スキルを使う」は `requires_skills` のままにする。迷ったら書かない。

## 読むべきファイル・実行推奨Grep

**項目を読む側を直すため（優先度: 高）**

- 読む: `registry/meta_field.yaml`、`maintenance/docs/skill-meta-fields.md`・`skill-tool-relations.md`
- 読む: `maintenance/scripts/skill/util/skill_tool_graph.py`・`query/rank_skill_risk.py`・`set/skill_meta_field_fill.py`
- Grep: `requiresSkills|requiresHooks`（`site/skills-site/`）

**検査の置き方を合わせるため（優先度: 中）**

- 読む: `maintenance/scripts/skill/check/check_skill_repo_tools.py` と、`maintenance/scripts/precommit/__main__.py`・`justfile` の登録箇所

## 触るファイル

### 新規

- `maintenance/scripts/skill/check/check_needs.py`・`maintenance/scripts/tests/test_check_needs.py`

### 変更

- `registry/meta_field.yaml`（最初に行う）— 2 項目を足し、`requires_skills` の説明を実態に合わせて「前提または関連する他スキル。自動では入らない」にする
- `maintenance/scripts/skill/util/skill_tool_graph.py`・`query/rank_skill_risk.py` とテスト — `needs_skills` も辺としてたどる
- `maintenance/scripts/precommit/__main__.py`・`justfile`・`AGENTS.md`・`skill/AGENTS.md`、`.github/workflows/umbrella-check.yml`
- `site/skills-site/` の `scripts/build-catalog.mjs`・`src/components/MetaFieldPanel.astro`・`tests/publication.test.mjs`・`AGENTS.md`
- `maintenance/docs/skill-meta-fields.md`・`skill-tool-relations.md`・`skill-risk-maintenance.md`・`hook-distribution.md`（`requires_hooks` の書き方の説明）
- 値を入れる `SKILL.md`（`meta.version` も上げる）

## 決定事項・注意点／落とし穴

- 検査する内容: `needs_skills` が `ai-tools.yaml` で配布するスキル 1 つに決まる。`needs_hooks` がフックカタログにあり `distributable: true`。`maintenance/plugin/**` は配布しないので書かない。`superpowers:...` のような外部のスキルも書けない。
- 循環は許す。互いに必須なら両方入れればよい。
- `task-tracker` は `needs_hooks: task_tracker_session` にする。今の `requires_hooks` の値は残す。
- `skills/` のプラグインには「CLI が無くても動く」という置き場所の基準がある。ツールについての項目は増やさず、今の `requires_repo_tools` に任せる。
- 項目が無い `SKILL.md` は `none` とみなし、全スキルへの補完も AI による自動判定もしない。必須の誤りは利用者に余計なものを入れるため、人が決める。
- 必須をたどって 4 個以上のスキルが入るものが出たら、書きすぎを疑って見直す。

## ルール更新ポイント

- `registry/meta_field.yaml` に意味を、`skill-meta-fields.md` に判断基準を、`skill-tool-relations.md` に新しい辺と「逆向きは宣言しない」を書く。

## 作業単位

- [x] 定義・保守スクリプト・検査・文書
- [x] `site`: 表示。アンブレラでポインタを更新する
- [x] 値の記入（`skills`・`tools` など）。アンブレラでポインタを更新する

## 進め方

- **実行主体**: `requires_skills` を持つ 73 スキルからの候補出しは、読み取り専用サブエージェント（スキル名・必須の相手・根拠の `ファイル:行` を返させる）。採否と編集はメインで、根拠の行を必ず読む。
- 検証: 検査・保守スクリプト・サイトのテストが通る。採用した一覧を `progress/02-needs.md` に残す。

## 計画との差分

- 採用は 4 件（`task-tracker`・`ai-chat-apps`・`sharing-browser-with-user`・`marp-deck`）。根拠と、見送った境界の例は [progress/02-needs.md](progress/02-needs.md)。
- アンブレラのフックはサブモジュールに未コミットの変更があると止まるので、アンブレラのコミットは作業単位ごとに分けず 1 つにまとめた。
