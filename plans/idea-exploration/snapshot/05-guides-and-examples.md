---
type: Plan Step
status: planning-breakdown
---

# 正式版のガイドと記入例を作る

## やること

確認済みの MVP と両題材の試用結果を正式テンプレートに反映する。

## 読むべきファイル

**正式化する内容（高）**: `progress/02-direction.md`、`progress/03-app-dogfood.md`、`progress/04-business-dogfood.md` と各実験先の入口・ガイド・成果物を読み、確定事項と残課題を拾う。

**配置・保守規約（高）**: `templates/core/AGENTS.md` と `templates/core/knowledge-vault/AGENTS.md` で正本・例の分離とリンクの閉じ方を確認する。

**完成条件（中）**: `templates/.claude/skills/template-create/SKILL.md` のリファイン項目を確認する。

## 触るファイル

新規 `templates/core/idea-exploration/AGENTS.md`、`CLAUDE.md`、`guides/`、`references/`。

## 決定事項

記録単位や状態値は試用結果から確定する。開始、分岐・合流・横断・再開、比較・引き継ぎの各場面を扱い、各ガイドに読む場面、作るもの、手順、完了条件を置く。参照例は導入先と同じ配置とし、リンクは references 内で解決する。

### 完了条件

入口から各ガイドと必要な例を辿れ、食品アプリの派生・合流・共有仮説・保留・比較・引き継ぎを例から理解できる。

### 成果物と責務

| 候補 | 内容・検証する判断 |
| --- | --- |
| `AGENTS.md` / `CLAUDE.md` | 目的、場面別の参照先、不変条件、記入例、保守時の検査。CLAUDE は AGENTS への参照 |
| `guides/start.md` | 断片からの開始、テーマや最初の案に最低限記す内容 |
| `guides/notes.md` | テーマ・案・共有メモの配置、必要な項目、状態値、リンクの正本 |
| `guides/explore.md` | 並行検討、派生・要素の交換・合流、横断検索、保留と再開 |
| `guides/handoff.md` | 観察・推測・未確認の区別、比較、検証や実装計画への引き継ぎ |
| `references/` | コピー先と同じ階層で、食品アプリの案・共有仮説・比較・引き継ぎを辿れる完成例 |

これらのファイル名と分割は候補。Step 02〜04 の結果を優先し、変えた場合は概要・Step 06〜09 に正しいパスと検査対象を反映する。テーマだけで始められること、案固有のメモと複数案に共有する根拠を区別できること、相対リンクの参照先と参照元の発見方法を例と手順で示すことは必要。

**読む順序**: `templates/core/AGENTS.md` で配置規約、Step 02 の確認内容と Step 03〜04 の修正・残課題、`templates/core/knowledge-vault/AGENTS.md` で guides と references の分離を確認する。正式化では未検証の仮案を規則にせず、ユーザーが確認した内容とドッグフードで試せた内容から決める。

## ルール更新ポイント

書式と状態値の正本を guides に置き、AGENTS は場面別の参照と不変条件を示す。

## 進め方

メインのエージェントがこのステップを1つの TODO として進め、結果を確認する。
