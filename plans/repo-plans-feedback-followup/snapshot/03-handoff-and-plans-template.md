---
type: Plan Step
status: ready
---

# Step 3: フェーズ3の終わりの切り替えと、plans 側の受け口

## やること

フェーズ3の完了を「参照を外す」だけで終わらせず、次の計画運用を同じ変更で入れる手順にする。完了後に目的が変わる要望は `plans/` で扱う、と手順に書く。plans テンプレートには、切り替え時の導入の一文、用語の対応を覚えるための表の対になる任意の対話の節、目的が変わるときの調査ステップを足す。

## 読むべきファイル

**切り替えの現状（優先度: 高）**

- 読む: `templates/core/repo-plans/guides/03-foundation.md` の進め方 6
- 読む: `templates/core/repo-plans/guides/phase-gate.md` の貼り付け方、推測の項目、フェーズ3の追加項目。共通チェックリストの asis の行は Step 1 と同様、変えない
- 読む: `templates/core/plans/README.md` の導入手順 3
- 読む: `templates/core/plans/guides/plan-writing.md` の「節構成」の表と「外部知識が必要な場合」
- 読む: `templates/core/README.md` の計画系の repo-plans の行
- 読む: フィードバックの R-4、R-5、R-11、レビュー結果の (c) に伴う R-4 の書き換え

**検査が拒否する書き方（優先度: 高）**

- 読む: `templates/core/check_readmes.py` — `## 前提と限界` に他テンプレート名があるとエラー。「別テンプレート」という語は README のどこにあってもエラー
- 読む: `templates/core/AGENTS.md` — 線引きは選び方ガイド。前提と限界は当該テンプレート自身の前提だけ
- 読む: `templates/core/plans/lint_plans.py` の `REQUIRED_SECTIONS` — 任意の節をこの定数に足さない

**対応表の値を写すため（優先度: 中）**

- 読む: `templates/core/repo-plans/guides/plan-format.md` の status とラフ案の status
- 読む: `templates/core/plans/guides/plan-writing.md` の status 6値と、`templates/core/plans/guides/rough-plan.md` のラフの4値

## 触るファイル

### 変更

- `templates/core/repo-plans/guides/03-foundation.md` — 進め方 6 を3手順にし、直後に用語の対応表
- `templates/core/repo-plans/guides/phase-gate.md` — 該当なしの書き方、推測の項目、フェーズ3の追加項目
- `templates/core/plans/README.md` — 導入手順 3 に、repo-plans から移るときの一文
- `templates/core/plans/guides/plan-writing.md` — 任意の対話の節の例、目的が変わる要望の調査ステップ
- `templates/core/README.md` — 計画系の repo-plans の使う場面に、完了後の移り先

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| 進め方 6 は次の3手順。(1) 以後の計画運用を決める。例は `plans` テンプレートの導入。導入しないと決めてもよい。導入した場合は、以後の目的が変わる要望も `plans/` で扱う（Step 2 で `plan-format.md` の `complete` に書いた置き場所と同じ意味）。(2) `asis.md` を「repo-plans は完了。以後の計画は {置き場所}」の1行に書き換え、`phase-status.md` と完了済み計画を残すか消すかを決める。(3) ルートの指示ファイルから `repo-plans/AGENTS.md` への参照を外し、同じ変更で次の運用への参照を足す。導入しないと決めた場合は、足す参照は無く、外すだけにする | R-4 とレビューの (c)。参照を外すだけでは計画運用が空白になり、フェーズ3を complete にできない。「使わない」はゲート側だけに残さず、手順(1)(3)にも書く |
| 手順の直後に対応表を置く。行は「計画の単位」「`status`」「rough の `status`（`dropped` と `abandoned` が対応）」「progress の置き場」「ユーザーとの対話の記録先」の5行。値の改名はしない。表の前に置く書式ガイドの名前は地の文にする（`guides/plan-format.md` と、plans テンプレートの `guides/plan-writing.md`）。Markdown の相対リンクにはしない | R-11。名前を揃えると両テンプレートの lint と記入例を全面的に直すことになり、得られるのは用語の統一だけ。相対リンクは、plans が隣に無い導入先と、フォルダ単体のコピーでリンク検査が落ちる。テンプレート集の中の自己検査だけでは検知できない |
| 対話の記録先の行は、repo-plans は計画内の「ユーザーとの対話」、plans は必須の節が無く概要に任意の節「ユーザーへの確認事項と回答」を置ける、と書く | R-11 / FB-P6。必須にすると `REQUIRED_SECTIONS` とサンプル全部が対象になる |
| フェーズ3の追加項目は「参照を外し、同じ変更で次の計画運用への参照を足した（または使わないと決めた）。`asis.md` に以後の置き場所を書いた。」 | R-4。ゲートを満たせる状態にする |
| 貼り付け方の説明に「該当する事柄が無い項目も `- [x]` にし、行末に『該当なし（理由）』と書く。根拠を書けない `- [x]` にしない。」を足す。推測の項目は「推測で埋めた値には『推測』と明記した（無ければ『該当なし』）。」 | R-5。lint は `- [ ]` の有無だけを見るので、スクリプトは変えない |
| `plans/README.md` の導入手順 3 に「repo-plans から移る場合は、ルートの repo-plans への参照を外すのと同じ変更で、この1行を足す。」を足す。`## 前提と限界` には書かない。「別テンプレート」とは書かない | R-4。`check_readmes.py` の拒否条件 |
| `plan-writing.md` の「節構成」の表の下に、任意の節の例として「ユーザーへの確認事項と回答」を1〜2行で示す。必須の表と `REQUIRED_SECTIONS` には足さない | R-11。repo-plans から移ると対話の記録先が無くなる。必須にしない |
| 「外部知識が必要な場合」の直後に、独立した見出し「目的・利用者・対象外が変わる場合」を置く。本文は「目的・利用者・対象外が変わる要望は、それを決める調査ステップを最初に置き、回答までは実装ステップに進まない。」API 調査の箇条書きには入れない | レビュー結果。R-2 の (c) の、plans 側の受け口。外部APIの節の中に置くと、外部知識が要るときだけの規則に読める |
| 選び方ガイドの計画系で、repo-plans の使う場面に「3フェーズの完了後は plans へ移り、以後の計画（目的が変わる要望を含む）は plans で扱う。」を足す。plans の行と、repo-plans の「使わない場面」の既存の線引きは維持する | R-4。比較は選び方ガイドに集約する。1文で足りる |
| アンブレラに導入済みの `plans/README.md` と `plans/guides/plan-writing.md` は触らない | 導入済みの計画運用と、テンプレート原本は別物。原本は `templates/core/plans/` |

対応表に書く値（ガイドから写す。この表が正本の再定義にならないよう、表の前に書式ガイドのファイル名を地の文で1行置く。相対リンクにはしない）:

| 概念 | repo-plans | plans |
| ---- | ---------- | ----- |
| 計画の単位 | フェーズフォルダの中の1ファイル | 1機能につき1フォルダ、または1ファイル |
| `status` | `drafting` / `revising` / `complete` | `planning-research` / `planning-breakdown` / `ready` / `implementing-started` / `implementing-in-progress` / `implementing-done` |
| rough の `status` | `drafting` / `promoted` / `dropped` | `drafting` / `ready-for-plan` / `promoted` / `abandoned` |
| progress の置き場 | `repo-plans/progress/`（フェーズごとに1ファイルへ追記してよい） | フォルダ方式は各プランの `progress/`。1ファイル完結はプラン本体の「完了記録」節 |
| 対話の記録先 | 計画の「ユーザーとの対話」 | 必須ではない。概要の任意の節「ユーザーへの確認事項と回答」 |

## ルール更新ポイント

- 選び方ガイド（`templates/core/README.md`）への1文が、このリポジトリの「ルール更新ポイント」に当たる追記。
- plans の必須節は変えないので、`lint_plans.py` の `REQUIRED_SECTIONS` は更新しない。
- repo-plans の `AGENTS.md` は Step 1 で更新済み。このステップから重複して編集しない。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: repo-plans のフェーズ3ガイドと完了ゲート、plans の README と plan-writing、選び方ガイド、を1コミットにする。
- テンプレート集のルートで次を実行する。
  - `uv run core/repo-plans/lint_repo_plans.py core/repo-plans`
  - `uv run core/check_readmes.py`
  - `uv run core/plans/lint_plans.py --examples core/plans/references`（必須節を変えていないことの確認）
- 記入例のゲート文言は Step 4。このステップの lint は、ガイドのリンクと README の検査語が通ることを確認する。
