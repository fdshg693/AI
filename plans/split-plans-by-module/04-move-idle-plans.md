---
type: Plan Step
---

# Step 4: 実行中でないプランを移す・分割する

## やること

- [概要の「移動先」](00-overview.md#移動先)のうち、Step 04 のプランを移す。
- 複数のリポジトリの作業が混ざった `windows-tests-and-vault-sample.md` を分割する。
  - `skill-tools-windows-tests` → `skill-tools-1-0` のステップ、`knowledge-vault-sample` → `templates`、`upstream-docs-sync-windows-tests` と `dogfood-powershell-deny` → アンブレラ（`maintenance/` のコードのため）。

## 着手条件

Step 3 が `main` に入り、全端末で移行が済んでいること。済んでいない端末があるなら、移すプランをその端末で触らないことをユーザーに確かめる。古いリンクのままの端末は、移した後もアンブレラ側の古いプランを編集し続け、取り込むときに「変更と削除」の衝突になる。

## 読むべきファイル・実行推奨Grep

**移してよい状態かを確かめるため（優先度: 高）**

- 読む: 各プランの概要の `status`・`steps`。`in-progress` のステップがあれば、移さず Step 5 に回す
- 実行: `git fetch` の後に `git log --oneline origin/main..origin/<作業ブランチ> -- plans`（端末ごと） — 未マージの更新があれば、先に取り込む。未 push の編集は見えないので、ユーザーに確かめる

**リンク切れを直すため（優先度: 高）**

- Grep: 移すプランの名前（リポジトリ全体。`experiments/cases/learn-repo-with-coach/README.md` などにある）
- Grep: `\]\(\.\./`（移すプランの中） — どのプランの `99-wrap-up.md` も `../guides/plan-execution.md` を指している

## 触るファイル

- 移動: `plans/plan-locks/` → `templates/plans/plan-locks/`
- 移動: `plans/skill-tools-1-0/` → `tools/plans/skill-tools-1-0/`
- 移動: `plans/repo-learning-coach/` → `skills/plans/repo-learning-coach/`
- 分割: `plans/windows-tests-and-vault-sample.md`
- 変更: 本プランの `00-overview.md` — `plan-locks` へのリンク
- 変更: 上の Grep で見つかった参照元

## 決定事項・注意点／落とし穴

| 決定                                                                                                            | 理由                                                                                                  |
| --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| 移したプランの概要に、移す前のパスとアンブレラの commit hash を 1 行残す                                        | リポジトリをまたぐと git の履歴が続かないため                                                         |
| 本文のパスはアンブレラのルート相対のまま残す                                                                    | `repo-layout.md` の「パスはどこでもアンブレラのルート相対で書く」に合わせる。直すのは壊れるリンクだけ |
| 分割した先が 1 ステップで足りるなら、単一ファイル完結プランにする                                               | 小さなフォルダを増やさないため                                                                        |
| 報告事項は、行き先のプランに写してから元を消す                                                                  | 元のプランは消えるため                                                                                |
| `skill-tools-1-0` に統合するとき、`windows-tests-and-vault-sample.md` との `depends_on`/`blocks`/`order` を外す | 同じプランのステップになるため。`04-windows-ci` の前に置く                                            |
| `plan-locks` を移すとき、本プランとの `depends_on`/`blocks`/`order` を両側から外す                              | リポジトリをまたぐ依存は書かないため。着手条件（本ステップの移動）は、移した時点で満たされる          |

- 移動はサブモジュールへの追加とアンブレラからの削除の 2 コミットになる（リポジトリが違うので、作業単位の 1 項目が 1 コミットにならない）。追加だけの所で止めると同じプランが 2 か所にあるので、削除まで続けて行う。追加を先にし、削除とポインタの更新を同じコミットに入れる。
- `lint_plans.py` は「報告が済んでいないプランが消えている」と警告する。移動なので問題ない。分割元の削除もユーザーの了承済み（2026-12-26）の範囲だが、写し漏れが無いことを確かめてから消す。

## ルール更新ポイント

- なし（置き場所の規約は Step 3 で書く）。

## 計画との差分

- 着手条件（Step 3 が `main` に入り、全端末で移行済み）を満たす前に、ユーザーの了承（2026-12-27）を得て進めた。リモートの全ブランチに未取り込みの更新が無いことは確かめた。
- `knowledge-vault-sample` は、アンブレラを経由せず `templates/plans/` に直接作った。二度書きになるため。
- `skill-tools-windows-tests` は、番号を再利用しない決まりに合わせて `07-windows-tests` とし、`steps` で `04-windows-ci` の前に置いた。
- アンブレラに残る 2 件は `plans/maintenance-windows-fixes.md` にした。

## 作業単位

- [x] `plan-locks`
- [x] `windows-tests-and-vault-sample.md` の分割（`skill-tools-1-0` への統合を含む。アンブレラの中で行う）
- [x] 分割した `knowledge-vault-sample` を `templates` へ
- [x] `skill-tools-1-0`
- [x] `repo-learning-coach`

## 進め方

- **実行主体**: メインエージェント。1 つ移すたびに `just plans` と lint・リンク検査を通す。
