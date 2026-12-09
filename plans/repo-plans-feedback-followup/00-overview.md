---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-asis-and-scope.md](01-asis-and-scope.md) — asis の更新契機と、規約の適用範囲・記録の置き場
- [x] [02-dialogue-and-format.md](02-dialogue-and-format.md) — 実行後の方針転換、ユーザーへの依頼の分け方、ラフ案と progress の書式
- [ ] [03-handoff-and-plans-template.md](03-handoff-and-plans-template.md) — フェーズ3から plans への切り替えと、plans テンプレート側の受け口
- [ ] [04-examples-and-lint.md](04-examples-and-lint.md) — 記入例、導入 README、残った README の lint

# repo-plans をドッグフードのフィードバックに合わせて直す

> 元の決定: `C:\C\agent-eval\temp\repo-plans-feedback.md` の R-1〜R-11 と「レビュー結果（2026-12-10）」。改善案はそこで採用済み。このプランはテンプレート原本への反映手順である。

## 要件

- 採用済みの R-1〜R-11 を、テンプレート原本 `templates/core/repo-plans/` と、切り替え先として触る `templates/core/plans/`、選び方ガイド `templates/core/README.md` へ反映する。
- 再開の入口としての asis、ルール化・スキル化の回数基準、形式だけの lint、場面表、計画の status 3値、骨格の質問・レビュー・回答の見出し、`phase-status.md` は維持する。
- フェーズ3の完了後に目的が変わる要望は、repo-plans を再実行せず、`plans/` の仕様を決める計画として扱う。

## 実装ステップ

1. [01-asis-and-scope.md](01-asis-and-scope.md) — R-1、R-4 の適用範囲、R-7 の AGENTS 側、R-10
2. [02-dialogue-and-format.md](02-dialogue-and-format.md) — R-2 のガイド、R-3、R-7 の書式、R-8
3. [03-handoff-and-plans-template.md](03-handoff-and-plans-template.md) — R-4 の手順、R-5 のゲート文言、R-11、plans 側
4. [04-examples-and-lint.md](04-examples-and-lint.md) — 記入例（R-2 の (c)、R-5、R-9）、導入手順（R-6）、lint

01・02・03 は触るファイルが重ならない。04 は 02 と 03 の文言が決まってから着手する。

## 主要な決定事項

| 決定                                                                                                           | 理由                                                                                                                              |
| -------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| 反映する範囲は R-1〜R-11 と、レビューで決まった R-2 の (c) だけ                                                | フィードバック側で採用済み。このプランで採否をやり直さない                                                                        |
| フェーズ3完了後の目的変更は `plans/` の仕様計画（調査ステップが最初。回答まで実装しない）                      | (c)。完了済みフェーズ1へ計画を足すと、lint のフェーズ順検査と衝突する                                                             |
| status の値、必須見出し（`PLAN_SECTIONS` と plans の `REQUIRED_SECTIONS`）、`phase-status.md` の存在は維持する | フィードバックの「維持する仕組み」。用語の統一（R-11）は対応表だけにし、値は揃えない                                              |
| 編集先はテンプレート原本（`templates/core/`）                                                                  | アンブレラに導入済みの `plans/guides` は、このリポジトリの計画運用の正本であり、テンプレート改訂で同時に書き換えない              |
| 他テンプレートとの線引きは選び方ガイドに書き、各 README の `## 前提と限界` には書かない                        | `templates/core/AGENTS.md`。`core/check_readmes.py` は前提と限界の他テンプレート名と、README 内の「別テンプレート」をエラーにする |
| 追加観察項目（圧縮後の再開、作ったルールが守られるか、など）はテンプレートに書かない                           | 未観測。次の利用で確かめる事項であり、原本の手順ではない                                                                          |

## 変更/新規ファイル一覧

（役割と確認観点は各ステップ）

### 新規

- なし

### 変更

- `templates/core/repo-plans/asis.md`
- `templates/core/repo-plans/AGENTS.md`
- `templates/core/repo-plans/guides/interaction-loop.md`
- `templates/core/repo-plans/guides/plan-format.md`
- `templates/core/repo-plans/guides/plan-skeleton.md`
- `templates/core/repo-plans/guides/01-specification-and-technology.md`
- `templates/core/repo-plans/guides/03-foundation.md`
- `templates/core/repo-plans/guides/phase-gate.md`
- `templates/core/repo-plans/README.md`
- `templates/core/repo-plans/lint_repo_plans.py`
- `templates/core/repo-plans/references/next-slice-boundary.md`
- `templates/core/repo-plans/references/README.md`
- `templates/core/repo-plans/references/complete/02-minimal-delivery/01-add-and-list.md`
- `templates/core/repo-plans/references/drafting/03-foundation/01-readme-and-rules.md`
- `templates/core/repo-plans/references/revising/03-foundation/01-readme-and-rules.md`
- `templates/core/repo-plans/references/complete/03-foundation/01-readme-and-rules.md`
- `templates/core/repo-plans/references/complete/01-specification-and-technology/01-worklog-first-slice.md`
- `templates/core/plans/README.md`
- `templates/core/plans/guides/plan-writing.md`
- `templates/core/README.md`

## ルール更新ポイント

- `templates/core/README.md` の計画系で、repo-plans の使う場面に「3フェーズ完了後は plans へ移り、以後の目的変更も plans で扱う」を1文足す（Step 3）。
- `templates/core/repo-plans/AGENTS.md` はテンプレートの規約そのものなので、Step 1 で本文を直す。新しいルールファイルは作らない。
- `templates/core/plans/guides/plan-writing.md` に、任意の対話の節の例と、目的が変わる要望の調査ステップを足す（Step 3）。必須節の表と `lint_plans.py` の `REQUIRED_SECTIONS` は変えない。
- `templates/core/plans/README.md` の導入手順に、repo-plans から移るときの参照の付け替えを1文足す（Step 3）。`## 前提と限界` には書かない。

## 進め方

- **実行主体**: メインのエージェント。追加調査は不要。
- **TODO化**: ステップ4つを、それぞれ1コミット／1レビュー単位にする。04 は 02 と 03 の後。
- プランレビュー1回の指摘は本文に反映済み。再レビューはしない。実行着手前に `uv run plans/snapshot_plan.py plans/repo-plans-feedback-followup` で初版を凍結する。このプランを書いた時点では取らない。
- 検査コマンドはテンプレート集のルートで実行する（アンブレラのルートからならパスの先頭に `templates/` を付ける）。各ステップの「進め方」に、そのステップで回すコマンドを書いた。
