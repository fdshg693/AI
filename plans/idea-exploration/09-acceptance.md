---
type: Plan Step
status: planning-breakdown
---

# 導入と利用操作を再検証する

## やること

README だけを使って正式版をテンプレート集外の空の作業先に導入し、MVP の代表操作とドッグフードで修正した操作を再実行する。

## 読むべきファイル

Step 02〜08 の確認結果、正式版の README・入口・ガイド、`templates/.claude/skills/template-review/SKILL.md`。

## 触るファイル

テンプレート集外の導入先、必要な `templates/core/idea-exploration/` の修正、`progress/99-completion.md`。

## 決定事項

派生・共有仮説・元案への復帰、合流、横断検索、保留からの再開、比較と引き継ぎ、および業務改善への適用を検証する。失敗を修正したら影響する操作と検査を再実行する。

### 完了条件

導入と上記操作が完了し、lint の正常・異常系、`uv run core/idea-exploration/lint_idea_exploration.py --examples core/idea-exploration/references`、`uv run .claude/skills/template-review/scripts/inspect_template.py core/idea-exploration`、`uv run core/check_readmes.py` が成功する。template-review の全基準 A、リンク・到達性・未処理 TODO を確認し、結果と残る制約を記録する。

## ルール更新ポイント

詰まった箇所は正本のガイドか導入手順に直接反映する。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
