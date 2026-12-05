---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-template-fixes.md](01-template-fixes.md) — learning-template の再開まわりの弱点を直す
- [ ] [02-new-experiment-case.md](02-new-experiment-case.md) — 直した版で新しい実験ケースを始める

# learning-template の再開まわりの修正と再実験 - 概要

## 要件

- `experiments/cases/android-app-strategy` の中間振り返り（[review-2026-12-06](../../experiments/cases/android-app-strategy/notes/review-2026-12-06.md)）で根拠が出た弱点のうち、弱点1〜3と弱点5を `templates/core/learning-template` で直す。
- 古いケースは凍結済み。直した版を取り込み、交絡のない条件で新しいケースを始める。
- 根拠のない弱点（制約の置き場所、テーマをまたぐ参照）と、1回しか起きていない弱点4は直さず、新しいケースで観察を続ける。

## 実装ステップ

1. [01-template-fixes.md](01-template-fixes.md) — 現在地の置き場所を1か所にする、途中で記録する規則を足す、概念欄の膨張を防ぐ、移植ガイドに学習以外の用途での読み替えを足す
2. [02-new-experiment-case.md](02-new-experiment-case.md) — 新しいケースを作り、古いケースの `work/` を新しい版へ移して、アンブレラの外で再開する

## 主要な決定事項

| 決定                                                                                                 | 理由                                                                                                                                                    |
| ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 古いケースは削除せず、凍結してコミットする                                                           | 7セッション分の観察と、戦略の検討内容（02 の競合調査など）は、新しいケースの出発点と比較対象になる                                                      |
| 新しい実験は別ケースにする                                                                           | 古いケースを凍結すると決めたため（利用者の指示）。目的は同じなので、新しいケースの README から古いケースへリンクし、引き継いだ理由を書く                |
| 現在地と次の一手の正本は、テーマの `PLAN.md` 冒頭の「現在地」節に1つだけ置く                         | 古いケースでは同じ「残り」が PLAN・テーマ AGENTS・study AGENTS・プロジェクト README に並び、毎回7ファイルを更新していた。再開の起点はいつも PLAN だった |
| テンプレートは学習用のまま保つ。戦略の検討など学習以外の用途での読み替えは、移植ガイドに例として足す | テンプレートの対象は学習。「決めたこと／分かったこと／AI の提案」の書き分けは、学習以外の用途での読み替えにあたる                                       |

## 変更/新規ファイル一覧

（各ファイルの役割は各ステップを参照）

### 新規

- `experiments/cases/<新ケース>/README.md`、`work/`、`notes/sessions.md`

### 変更

- `templates/core/learning-template/references/AGENTS.md`
- `templates/core/learning-template/references/study/AGENTS.md`
- `templates/core/learning-template/references/study/{topic}/AGENTS.md`
- `templates/core/learning-template/references/study/{topic}/PLAN.md`
- `templates/core/learning-template/guides/03-agent-instructions.md`
- `templates/core/learning-template/guides/04-adapting.md`
- `experiments/cases/android-app-strategy/README.md`（反映欄に PR またはコミットを記録する）

## ルール更新ポイント

- `templates/core/learning-template/references/AGENTS.md` の「ドキュメント管理」（Step1）: 現在地の正本と、途中で記録する規則。テンプレートの規約は `templates/core/learning-template/AGENTS.md` の「編集時のルール」に従い、guides と references を対で更新する

## 進め方

- **TODO化**: ステップ一覧の各項目を1つの TODO にする。Step2 は Step1 のコミットが確定してから始める。
