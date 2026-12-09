---
type: Plan Step
status: implementing-done
---

# Step 4: 記入例、導入時の README、残った README の lint

## やること

Step 2 と Step 3 の文言に、記入例と導入 README を合わせる。フォルダごとコピーすると README が残ることを手順の本体にし、導入先の lint がその README をリンク切れではなく専用のエラーで知らせるようにする。

## 読むべきファイル

**例が古い主張をまだ持っている箇所（優先度: 高）**

- 読む: `templates/core/repo-plans/references/next-slice-boundary.md` 全体。特に A の計画例、「B: repo-plans のフェーズ1へ戻る」、振り分けの基準の2行目
- 読む: `templates/core/repo-plans/references/README.md` の「最終状態」の最後の箇条書き（チーム共有はフェーズ1から、と書いてある）
- 読む: `templates/core/repo-plans/references/complete/03-foundation/01-readme-and-rules.md` の完了条件、未決事項（repo-plans に戻す、と書いてある）、フェーズ完了ゲート
- 読む: 同じフェーズ3計画の `drafting/` と `revising/` にある「参照を外した」の完了条件
- 読む: `templates/core/repo-plans/references/complete/02-minimal-delivery/01-add-and-list.md` の「回答と反映」（初回デモの行がすでに実行後のフィードバック）
- 読む: `complete/` の3計画のゲートにある推測の項目
- 読む: フィードバックの R-2 の (c) の反映指示、R-5、R-6、R-9

**lint の分岐（優先度: 高）**

- 読む: `templates/core/repo-plans/lint_repo_plans.py` の `run` と `lint_links`、モジュール先頭の検査一覧
- 読む: `templates/core/repo-plans/README.md` の導入手順 1 と、フェーズ3で1行を外すと書いてある箇所、末尾の「テンプレートを編集するとき」
- Grep: `templates/core/repo-plans/references` の `参照を外` と `フェーズ1へ戻` と `repo-plans に戻` — 手順を変えたあとに古い行き先が残っていないこと

## 触るファイル

### 変更

- `templates/core/repo-plans/references/next-slice-boundary.md` — A は要旨と明示する。B は `plans/` の仕様の計画へ振り分ける
- `templates/core/repo-plans/references/README.md` — 最終状態の、チーム共有の行き先
- `templates/core/repo-plans/references/complete/02-minimal-delivery/01-add-and-list.md` — 「回答と反映」に時点の列
- `templates/core/repo-plans/references/complete/01-specification-and-technology/01-worklog-first-slice.md` — 推測のゲート項目
- `templates/core/repo-plans/references/complete/02-minimal-delivery/01-add-and-list.md` — 同上（時点の列と同じファイル）
- `templates/core/repo-plans/references/drafting/03-foundation/01-readme-and-rules.md` — 参照を外す完了条件
- `templates/core/repo-plans/references/revising/03-foundation/01-readme-and-rules.md` — 同上
- `templates/core/repo-plans/references/complete/03-foundation/01-readme-and-rules.md` — 完了条件、未決事項の行き先、ゲートのフェーズ3項目と推測の項目
- `templates/core/repo-plans/README.md` — 導入手順をフォルダコピーと README 削除にし、フェーズ3の1行の扱いを Step 3 の手順に合わせる
- `templates/core/repo-plans/lint_repo_plans.py` — 導入先にテンプレート用 README が残っていたときの専用エラー

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                     | 理由                                                                                                                                                                                                                                                                                        |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A の「作る計画」に「以下は要旨。実際の書式（frontmatter・必須の節）は plans テンプレートの `guides/plan-writing.md` に従う。」を足す。コードブロックは要旨のまま、必須節へ書き換えない。`plans` への相対リンクは張らない                                                                                 | R-9。導入先に plans が無いとリンクが切れる。対応表（`references/README.md` の表）は変えない                                                                                                                                                                                                 |
| B の見出しは「B: `plans/` で仕様を決める計画から始める」。本文の「新しい repo-plans のフェーズ1で質問する」は「`plans/` の仕様の計画で、目的・利用者・対象外を決め直す調査ステップから始め、回答の前に保存先や同期の技術を選ばない」に変える。質問文そのものは残す                                       | R-2 の (c)。質問の中身は境界の例として有効で、行き先だけが古い                                                                                                                                                                                                                              |
| 振り分けの2行目の行き先は「`plans/` の仕様の計画（目的・利用者・対象外を決め直す調査ステップから始める）」                                                                                                                                                                                               | レビュー結果。repo-plans を再び回さない                                                                                                                                                                                                                                                     |
| `references/README.md` の最終状態の最後を「日付絞り込みも、チーム共有のように目的・利用者・対象外が変わる要望も、`plans/` の計画から始める。後者は仕様を決め直す調査ステップが最初。」にする                                                                                                             | 境界例を直したあと、入口の一文が古い行き先を教えると食い違う。対応表の行は R-9 のとおり維持する                                                                                                                                                                                             |
| `complete/03` の未決事項「利用者層や保存先が変わる場合は repo-plans に戻す」と、その次の「保存形式の移行は別の縦切り」を、どちらも完了後の `plans/` の計画にする。移行は、移行対象と互換性をその計画に書く。境界例へのリンクは残す。行き先は Step 2 の `plan-format.md` の `complete` の文と矛盾させない | 同じ引継ぎの中に、戻す先が repo-plans のままの行と、保存形式の変更なのに縦切り先が曖昧な行が残っている。振り分け基準では保存形式が変わる場合も `plans/` の仕様計画                                                                                                                          |
| フェーズ3の記入例3時点の「参照を外した」で終わる完了条件と、complete のゲートのフェーズ3項目を、Step 3 で決めたゲートの文言に合わせる                                                                                                                                                                    | 記入例が古い完了条件の手本になる                                                                                                                                                                                                                                                            |
| `complete/` の3計画の推測の項目は「該当なし（担当者・期限・未確認の数値は置いていない）」にする。complete/03 の別項目にある「このフェーズでは該当なし」は、すでに理由付きなので文面を維持する                                                                                                            | R-5。worklog の完了例に、担当者・期限・未確認の数値は無い                                                                                                                                                                                                                                   |
| `complete/02` の「回答と反映」に列「時点」を足し、既存のデモの行は「実行後」とする。行を新規に足さない。他の記入例の表には列を足さない                                                                                                                                                                   | 既存の4行がすでに実行後のフィードバック。骨格が手本の列を持ち、完了例の1表が埋まった状態になれば R-2 の「1行を足す」は満たされる。全表の改稿はしない                                                                                                                                        |
| 導入手順 1 は「このフォルダを新規リポジトリの `repo-plans/` へコピーし、`repo-plans/README.md` を削除する（テンプレート置き場への相対リンクを含み、削除しないと lint がエラーになる）。」表は、削除後に残るものの一覧として残す                                                                          | R-6。フォルダコピーが自然な操作で、現状の「コピーしない」はコピーされるファイルの中にしか無い                                                                                                                                                                                               |
| 導入手順の「フェーズ3の完了時に外す」は「外し、同じ変更で次の計画運用への参照を足す」にし、フェーズ3ガイドと完了ゲートへリンクする。`plans` という名はここには繰り返さない                                                                                                                               | Step 3 が手順の正本。README の前提と限界は比較を書かない節のまま維持する                                                                                                                                                                                                                    |
| 専用エラーは、`--examples` ではなく、検査対象の親に `check_readmes.py` が無いときだけ、検査対象直下の `README.md` に出す。メッセージは「テンプレート用の README.md が残っている。削除する」。そのファイルのリンク切れは出さない                                                                          | R-6。テンプレート置き場の自己検査（`core/repo-plans`。親は `check_readmes.py` がある `core/`）と、`--examples`（対象は `references/` で、そこの README は記入例の入口）では README が正しい。導入先に残った README は、相対リンクが切れるファイルそのものなので、リンク切れを重ねて出さない |
| 親に `check_readmes.py` があるかの判定で、テンプレート自己検査と導入先を分ける。導入先のルートに同名ファイルがあると専用エラーが出ない、という余地は受け入れる                                                                                                                                           | 中身で判定すると、コピーされた README もテンプレート用と区別できない。FB は判定が難しければ文言だけ、としているが、親ディレクトリのファイルの有無で分けられる                                                                                                                               |
| モジュール先頭の検査一覧に、この専用エラーの条件を1行足す                                                                                                                                                                                                                                                | 検査内容の説明が `lint_repo_plans.py` の docstring にある                                                                                                                                                                                                                                   |

## ルール更新ポイント

- なし。このステップは記入例、導入 README、検査スクリプト。選び方ガイドは Step 3 で更新済み。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 境界例と入口の行き先、フェーズ3記入例と推測の項目と complete/02 の列、README と lint、を1コミットにする。
- テンプレート集のルートで次を実行し、エラー 0 で終える。
  - `uv run core/repo-plans/lint_repo_plans.py --examples core/repo-plans/references`
  - `uv run core/repo-plans/lint_repo_plans.py core/repo-plans`
  - `uv run core/check_readmes.py`
- 自己検査（2本目）では専用エラーが出ないこと、`--examples` でも出ないことを、出力に「テンプレート用の README」が無いことで確認する。導入先に README が残った場合は、`core/repo-plans` 一式を、親に `check_readmes.py` が無い一時ディレクトリへコピーして同じ lint にかける。専用エラーが1件増え、その README のリンク切れは出ないこと。それ以外はコピー元の自己検査と同じであること。確認に使ったディレクトリは残さない。
