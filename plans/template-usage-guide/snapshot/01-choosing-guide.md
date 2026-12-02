---
type: Plan Step
status: planning-breakdown
---

# Step1: core/README.md を選び方ガイドに作り替える

## やること

- core/README.md の `## 一覧` を次の構成に書き換える（見出し `## 一覧` は残す）。
  1. 場面から選ぶ表：場面（例：既存コードに機能を足す、外国語会話の練習ログを直してもらう）→ テンプレート → 対応する starter（あれば）
  2. 系統別の表（計画系・学習系・記録系）：テンプレートごとに「使う場面」「使わない場面と代わり」を 1 行ずつ
  3. 系統をまたぐ線引きの箇条書き（decisions ⇔ plans、decisions ⇔ applied-quiz、threads ⇔ decisions、practice-review ⇔ knowledge-vault）
  4. `### どれも合わないケース`：具体例を 5 つ前後
- 今の一覧の各行の説明（何のテンプレートか・何が含まれるか）は系統別の表に統合し、二重に残さない。
- 各 README の冒頭にある境界の文（下記）の内容を、2・3 に漏れなく移す。README からの削除は Step2 で行う。

## 読むべきファイル

### 境界の文の移し先を決めるため（必読）

- `templates/core/applied-quiz/README.md` 5 行目、`decisions/README.md` 3・5 行目、`learning-template/README.md` 8・9 行目、`plans/README.md` 7 行目、`practice-review/README.md` 5 行目、`repo-plans/README.md` 3 行目、`threads/README.md` 7 行目
- 確認用：`rg -n "別テンプレート|境界" templates/core/*/README.md`

### 「使う／使わない場面」を書くため

- 各テンプレートの README 冒頭と AGENTS.md の目的の文
- `templates/starter/README.md` の一覧（場面の表の starter 列）

## 触るファイル

- 変更：`templates/core/README.md`

## 決定事項

- 表の列は「テンプレート｜使う場面｜使わない場面（→代わり）」に揃え、各セルは 1〜2 文にする。詳しい説明は各 README へリンクする。
- 「使わない場面」の代わりが core の外（例：普通のメモ、Issue トラッカー）なら、そう書く。
- `## 使い方` 節は今のまま残す。

## ルール更新ポイント

- なし（ルールは Step4 でまとめて入れる）

## 進め方

メインのエージェントが書く。1 TODO・1 コミット。
