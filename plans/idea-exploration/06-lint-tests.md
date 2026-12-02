---
type: Plan Step
status: planning-breakdown
---

# lint の正常系と異常系を先に用意する

## やること

確定した記録規則を基に、lint 実装に先立って入出力を確認するテストを書く。

## 読むべきファイル

Step 05 のガイドと例、`templates/core/plans/lint_plans.py` のエラー形式。

## 触るファイル

新規 `templates/core/idea-exploration/tests/test_lint_idea_exploration.py`。

## 決定事項

テーマの入口のみと記入例を正常系とし、確定した必須項目・状態値の誤りや内部リンク切れを異常系にする。検討順や候補数は制限しない。

### 完了条件

成功時の終了コードと、失敗時の非0終了・位置付きエラーを確認するテストが揃う。未実装による失敗を確認し Step 07 へ渡す。

## ルール更新ポイント

検査の期待値は guides の書式に合わせる。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
