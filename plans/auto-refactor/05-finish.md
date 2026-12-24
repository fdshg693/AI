---
type: Plan Step
---

# Step 05: 手順・スキル・規約を整えて完成させる

## やること

- 起動・途中経過の確認・再開・監査・取り込み（版上げと `uv.lock` を含む）・片付けを、初めて使うエージェントが文書だけで行えるようにする。
- 設計判断・ゲートの基準・測った品質・限界を文書に残す。
- 既存の手順との矛盾を解消する。
- 文脈を持たないエージェントに、文書だけで小さなキャンペーンを最後まで行わせ、詰まった箇所を直す。

## 読むべきファイル

- `maintenance/docs/AGENTS.md`・`maintenance/docs/skill-improving-meta-skills.md` — 文書の書式と、置き場所の決め方
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`・`maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`
- `plans/auto-refactor/progress/` — 実測値と、実際に詰まった点

## 触るファイル

- `maintenance/auto-refactor/README.md`（変更） — 入口
- `README.md`（変更） — `maintenance/` の中身の一覧
- `maintenance/docs/auto-refactor.md`（新規）・`maintenance/docs/index.md`（再生成）
- `maintenance/docs/static-analysis.md`・`maintenance/docs/repo-layout.md`（変更）
- `maintenance/plugin/skills/running-auto-refactor/SKILL.md`（新規）
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`・`maintenance/plugin/README.md`・`maintenance/README.md`（変更）
- `plans/auto-refactor/progress/`（変更） — 完了記録

## 決定事項・注意点

- 品質は「どの版・モデル・件数で測ったか」と一緒に書く。測っていない対象やモデルに広げて書かない。
- モデルを替えたら、Step 04 の欠陥を混ぜた試験を流し直すと書く。
- CI や定期実行には繋がない。課金と取り込みの判断があるので、起動は人が行う。必要になったら `workflow/automation` を使う別のプランにする。
- スキルには手順だけを書き、基準は `maintenance/docs/auto-refactor.md` へ任せる。
- 残ったクローンは、未取り込みの採用コミットが無く、証跡がクローンの外にあることを確かめてから消す。

## ルール更新ポイント

- `finding-refactor-targets` に、自動で回す場合の入口と、対象をユーザーと決める規則の例外を書く。
- `repo-layout.md` の「リポジトリ都合」の置き場所に `maintenance/auto-refactor` を足す。
- `SKILL.md` を変えたら `meta.version` を上げる。

## 作業単位

Step 04 の後に決める。

## 進め方

文書はメインが書き、確認は文脈を持たないサブエージェントに任せる。「文書とスキル」「既存文書の更新」「初見での通し確認」をそれぞれ 1 つの TODO とする。
