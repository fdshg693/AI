---
type: Plan Step
status: planning-breakdown
---

# 導入と利用操作を再検証する

## やること

README だけを使って正式版をテンプレート集外の空の作業先に導入し、MVP の代表操作とドッグフードで修正した操作を再実行する。

## 読むべきファイル

**利用者の導線（高）**: `templates/core/idea-exploration/README.md` から入口・ガイドを辿り、導入に必要な情報が揃っているか確認する。

**再現対象（高）**: `progress/02-direction.md`、`progress/03-app-dogfood.md`、`progress/04-business-dogfood.md` で確認済み方向性と修正した操作を特定する。

**評価基準（中）**: `templates/.claude/skills/template-review/SKILL.md` と Step 06〜08 の検査・登録先を確認する。

## 触るファイル

テンプレート集外の導入先、必要な `templates/core/idea-exploration/` の修正、`progress/99-completion.md`。

## 決定事項

派生・共有仮説・元案への復帰、合流、横断検索、保留からの再開、比較と引き継ぎ、および業務改善への適用を検証する。失敗を修正したら影響する操作と検査を再実行する。

### 完了条件

導入と上記操作が完了し、lint の正常・異常系、`uv run core/idea-exploration/lint_idea_exploration.py --examples core/idea-exploration/references`、`uv run .claude/skills/template-review/scripts/inspect_template.py core/idea-exploration`、`uv run core/check_readmes.py` が成功する。template-review の全基準 A、リンク・到達性・未処理 TODO を確認し、結果と残る制約を記録する。

### 導入後に通すシナリオ

Step 08 の README のみを使い、テンプレート集の外に用意した空の作業先へコピー・置換し、ルートの指示ファイルへの参照を追加して初回検査する。以下はガイドを入口から読み、先行ステップの作り手の記憶に頼らず実行する。

| シナリオ                              | 期待する結果                                           |
| ------------------------------------- | ------------------------------------------------------ |
| 「月額制なら成り立つか」から開始      | 入口だけで未確定の事業性仮説を書ける                   |
| 2案を並行し、提供方法を差し替えて派生 | 元案が残り、派生元・変更点と共有根拠へ辿れる           |
| 2案を合流し、論点を横断               | 両方の元案と引き継いだ要素、共通の論点を見つけられる   |
| 保留後、保存記録だけで再開            | 再開条件・最後の比較・根拠を見つけ、比較を更新できる   |
| 検証・実装計画へ引き継ぐ              | 対象案・理由・根拠・未検証仮説・試行・見極め条件が揃う |
| 業務改善を観察から始める              | アプリ固有欄なしで観点を追加し候補を比較できる         |

`progress/99-completion.md` に導入先、実行した手順、各ケースの期待・実際、成果物の位置、修正箇所と再実行結果、各検査の結果、残る制約を書く。正式版で新たに判明した不備は対応するガイド等へ直し、失敗ケースと影響ケースを再実行する。評価では `inspect_template.py` の機械的な列挙に加え、template-review の典型タスクと各評価基準を人が判定する。

## ルール更新ポイント

詰まった箇所は正本のガイドか導入手順に直接反映する。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
