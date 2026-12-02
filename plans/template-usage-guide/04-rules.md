---
type: Plan Step
status: planning-breakdown
---

# Step4: ルールを AGENTS.md とスキルに入れる

## やること

- `templates/core/AGENTS.md`：「テンプレートを追加したら一覧を更新する」を次に置き換える。
  - 追加・範囲を変えたら、選び方ガイド（`README.md#一覧`）の該当する系統表の行と、そのテンプレートの README の `## 前提と限界` を直す
  - 他テンプレートとの比較・線引きは選び方ガイドにだけ書き、各 README には書かない（理由を 1 行添える）
  - 直したら `uv run core/check_readmes.py` を実行する
- `templates/.claude/skills/template-create/SKILL.md`
  - README の構成（手順6）に `## 前提と限界` を足す
  - 手順8の「既存テンプレートとの境界がある場合は、相手の README にも1行足す」を「選び方ガイドの系統表に1行足し、必要なら系統をまたぐ線引きを足す」に置き換える
  - 検証（手順7）に `check_readmes.py` を足す
- `templates/.claude/skills/template-review/SKILL.md`
  - 評価基準 2（README との責務分担）に「`## 前提と限界` があり、他テンプレートとの比較を含まないか」「選び方ガイドに載っているか」を足す

## 読むべきファイル

### 置き換え箇所を特定するため（必読）

- `templates/core/AGENTS.md`
- `templates/.claude/skills/template-create/SKILL.md`（README の構成・手順6〜8）
- `templates/.claude/skills/template-review/SKILL.md`（評価基準 2・5）

## 触るファイル

- 変更：`templates/core/AGENTS.md`
- 変更：`templates/.claude/skills/template-create/SKILL.md`
- 変更：`templates/.claude/skills/template-review/SKILL.md`

## 決定事項

- スキルにはルールの要約とリンクだけを書き、正本は core/AGENTS.md に置く（正本を 1 つにする方針に合わせる）。
- スキルの scripts（生成する README の雛形など）に README の構成が埋め込まれていないかを確認し、あれば `## 前提と限界` の TODO を足す。

## ルール更新ポイント

- このステップ自体がルール更新。

## 進め方

メインのエージェントが行う。1 TODO・1 コミット。最後に `uv run core/check_readmes.py` と `uv run plans/lint_plans.py plans` を実行する。
