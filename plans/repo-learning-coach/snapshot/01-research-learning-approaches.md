---
type: Plan Step
status: ready
---

# Step 1: 学習支援の手法・事例とスキル規約の事前調査

> [00-overview.md](00-overview.md) の続き。

## やること

MVP の設計（対話の流れ・理解度の段階・進捗ファイルの形）を固めるため、既存の手法・事例と、このリポジトリのスキル規約を調べる。コードは書かない。結果は要約して本ステップの「調査結果」と [02-mvp-skill.md](02-mvp-skill.md) の本文へ直接反映する。

## 調査観点・キーワード

**外部の手法・事例（Web。`web-lookup` スキルを使う）**

- Claude Code の `Learning` / `Explanatory` 出力スタイル — 何をしていて、本スキルと何が重なるか（重なるなら差別化点を明確にする）
- 公開されているコードベース学習・チュータリング系の Agent Skill / プロンプト（GitHub・grep.app）— 進捗ファイルを持つ例があるか、その書式
- 学習科学の手法のうち対話に落とし込めるもの: 想起練習（retrieval practice）、間隔反復、Bloom の分類（覚える→説明する→予測する→変更する）、ソクラテス式問答、足場かけ（scaffolding）— 「理解度の段階」と「次の一歩の大きさ」の設計に使う
- 初心者が新しいコードベースに入るときのオンボーディング手法（エントリポイントから辿る、1機能を端から端まで追う、等）

**リポジトリ内の規約（ファイルを読む）**

- `skills/plugins/cc-knowledge/skills/writing-skill/writing.md`・`bestpractices.md` — SKILL.md の書き方・分量・同梱ファイルの分け方
- `skills/plugins/no-code/skills/interactive-learning/` — 進捗保存・復習を持つ既存の学習スキル。description の起動条件の重なりと、進捗データの持ち方で流用できる点
- `maintenance/plugin/skills/exploring-this-repo/SKILL.md` — このリポジトリを題材にしたとき競合して起動しうるスキル。役割の線引き
- `skills/plugins/coding/skills/crafting-learning-prompts/` — 兄弟スキルの AskUserQuestion の使い方・理解度ラベル（観察できる行動で書く表）を流用できるか
- `maintenance/docs/skill-meta-fields.md`・`registry/meta_field.yaml` — 新規スキルの `meta` の埋め方
- `skills/plugins/topics/skills/codegraph-docs/SKILL.md` — 地図づくりに codegraph を「あれば使う」とき、どのコマンドが要るか

## 調査結果（後続ステップから参照する）

（実行時に要約 + 参照URLを書く）

## 進め方

- **実行主体**: Web 調査は `general-purpose` サブエージェントに委任し、「要約 + URL」だけを返させる。リポジトリ内規約はメインが読む（Step2 で直接使うため）。設計への採否はメインが判断する。
- **TODO化**: ステップ全体で1項目。要約を書き、Step2 の決定事項を更新したら完了。
