---
type: Plan Step
status: planning-breakdown
---

# MVP を作り代表操作を試す

## やること

家庭の食品を期限前に使い切るアプリを題材に、テンプレート集の外の実験用フォルダに利用者が開く入口、短い操作ガイド、記入済み成果物を最小限作る。断片的な相談から始め、通知案から入力方法を変えた案に派生し、献立案とも共有する登録負担の仮説を参照して元案に戻る。

## 読むべきファイル

`templates/core/README.md` と `templates/core/knowledge-vault/README.md`、`templates/core/plans/README.md`、`templates/core/repo-plans/README.md` で対象と引き継ぎ先を確認する。`templates/.claude/skills/template-create/SKILL.md` の MVP 手順を読む。

## 触るファイル

- 新規：テンプレート集外の `temp/idea-exploration-mvp/` に入口、ガイド、記入済みの案と共有仮説。
- 新規：このプランの `progress/` に操作、結果、迷い、試用中の変更と実験場所を記録。

## 決定事項

テーマの入口・案・共有ノートを相互参照する構造を仮置きする。正規のファイル構成、書式、タグ、状態値は固定しない。入口から実際にガイドを辿り、作り手の補足判断を記録する。

### 完了条件

派生先から共有仮説と元案へ移動でき、元案から派生先を見つけられる。操作前後の例、詰まった点、変更と未確定事項を提示できる。正式な雛形、lint、一覧登録は後段で行う。

### 試す仮の構造と操作

仮の配置は実験先をルートとして `AGENTS.md`（入口）、`guides/explore.md`（開始・派生・参照・復帰の短い手順）、`ideas/food-waste/README.md`（問いと案への入口）、`ideas/food-waste/branches/notification.md`、`ideas/food-waste/branches/meal-plan.md`、`ideas/food-waste/notes/registration-effort.md` とする。案と共有メモはテーマ配下に置く。これは実験用の仮説であり、正式版の形式を固定しない。

| 操作 | 入力・更新 | 期待する結果 |
| --- | --- | --- |
| 始める | 「食材を期限前に使い切りたい」からテーマと通知案を記録 | 入力時に対象者や収益など未決の欄を埋めなくても開始できる |
| 共有する | 通知案と献立案から登録負担の仮説へリンク | 同一の仮説を複製せず両案から参照できる |
| 派生する | 通知案から入力方法を変えた案を作り、元案・変えた点を記録 | 元案の内容を残し、違いが読める |
| 戻る | 派生先から共有仮説、元案へリンクを辿り、元案から派生先を探す | 相対リンクまたは明示された検索手順で往復できる |

**読む順序**: `templates/core/README.md` で新設の根拠、`templates/core/knowledge-vault/README.md` で既存記録との違い、`templates/core/plans/README.md` と `templates/core/repo-plans/README.md` で引き継ぎ先を確かめる。`templates/.claude/skills/template-create/SKILL.md` の MVP の制約を確認してから作る。

**試用記録**: `progress/01-mvp.md` に実験先の絶対パス、開始時の入力、辿ったファイル、操作前後、期待と実際、ガイドにないため自分で補った判断、詰まりと修正を記す。確認用に入口と前後の短い抜粋を示せる状態にする。実験先はテンプレート集の外に作る。正式な雛形や lint はここでは作らない。

## ルール更新ポイント

試した手順は MVP のガイドに書き、正式版の規則は試用と方向性確認の後に確定する。

## 進め方

メインのエージェントが入口から実操作し、このステップを1つの TODO として記録する。
