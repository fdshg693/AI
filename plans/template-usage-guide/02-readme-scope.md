---
type: Plan Step
status: planning-breakdown
---

# Step2: 各 README に「前提と限界」を足し、境界の文を消す

## やること

- core の 9 テンプレートの README に `## 前提と限界` を追加する。導入手順の前に置く。
  - 書くのはそのテンプレート自体の前提（例：AGENTS.md を読むエージェントと作業する、Markdown が正本、lint を回す運用）と、向かない状況（例：規模・期間・人数・対象の性質）だけ。**他テンプレート名は書かない**。
- README 冒頭にある他テンプレートとの境界の文（Step1 で選び方ガイドへ移したもの）を消し、代わりに「他テンプレートとの使い分けは [選び方ガイド](../README.md#一覧)」と 1 行リンクする。
- 導入上の依存（threads が plans を `threads/planning/` として内包する等）の記述は残す。

## 読むべきファイル

### 消す文とその移し先の対応を確認するため（必読）

- Step1 で書き換えた `templates/core/README.md`
- `rg -n "別テンプレート|境界" templates/core/*/README.md`

### 前提と限界の材料

- 各テンプレートの README 冒頭（対象・含まれるもの）と `guides/` の考え方・導入ガイド（例：`knowledge-vault/guides/01-philosophy.md`、`learning-template/guides/04-adapting.md`。`rg -n "向かない|対象外" templates/core/*/guides` で既存の記述を拾う）

## 触るファイル

- 変更：`templates/core/{applied-quiz,decisions,knowledge-vault,learning-template,plans,practice-review,repo-plans,spoken-script,threads}/README.md`

## 決定事項

- spoken-script の README は見出しのない短い形なので、`## 前提と限界` を足すときに他の節との並びを崩さないようにする（導入手順は `guides/adopting.md` へのリンクのまま）。
- guides 側に既に「向かない」記述がある場合は、README には要約とリンクだけ書き、内容を重複させない。
- README は starter にコピーされないため、starter の同期は不要。

## ルール更新ポイント

- なし（Step4）

## 進め方

メインのエージェントが 9 個まとめて書く。1 TODO・1 コミット。
