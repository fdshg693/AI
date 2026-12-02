---
type: Plan Step
status: planning-breakdown
---

# 書式と参照を検査する lint を作る

## やること

標準ライブラリで動く記録の整合性検査を実装する。

## 読むべきファイル

Step 05 のガイドと Step 06 のテスト。

## 触るファイル

新規 `templates/core/idea-exploration/lint_idea_exploration.py` と必要なテスト修正。

## 決定事項

`--examples` に対応し、失敗は `path:line: message` と非0終了で伝える。検査とガイドの正本を同期する。

### 完了条件

Step 06 の正常系・異常系と記入例が通り、意図的な不正を検出できる。

## ルール更新ポイント

検査対象の定義はガイドを正本とし、実装との対応を明示する。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
