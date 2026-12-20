---
type: Plan
status: implementing-done
order: 2/2
depends_on:
  - gemini-helium-adoption/00-overview.md # Step 1 の比較と差分の取り込みが終わっていること
---

## 実装ステータス

- [x] テストを足してから `classify_rollup` を整理し、実行待ちの外部チェックの数え方も直して、判定を記録する

# `classify_rollup` の二重処理をなくす

## やること

- `diagnosing-actions` スキルの `actions_report.py` にある `classify_rollup`（83 行・認知的複雑度 54）を小さくする。下の `PENDING` の修正のほかは、動作を変えない。
- 1 件分の URL の解析と `ParsedCheck` の組み立てを関数に出し、2 か所の重複をなくす。
- cancelled のチェックは 1 回目の走査で組み立てておき、ログを取りに行く失敗が 1 件も無いときは、それを繰り上げる。全件を読み直す 2 回目の走査はやめる。
- `state` が `PENDING`・`EXPECTED` の外部チェックを、失敗（`external_failures`）ではなく未完了（`pending`）に数える。今は `state` が conclusion としても読まれ、実行待ちが失敗として報告される。
- 直した後もファイルは 500 行を超えるので、[static-analysis](../maintenance/docs/static-analysis.md) の「大きくてもそのままにするもの」に記録する。

## 読むべきファイル・実行推奨Grep

**今の動作を確認するため（優先度: 高）**

- 読む: `skills/plugins/cicd/skills/diagnosing-actions/actions_report.py` の `classify_rollup`・`parse_url`・`ParsedCheck`・`RollupSummary`
- 読む: 同じファイルの `collect_pr_target`・`group_checks`・`notes_from_rollup` — 結果の使われ方
- 読む: `skills/plugins/cicd/skills/diagnosing-actions/tests/test_actions_report.py` の `classify_rollup` の 2 件

**記録の書き方を確認するため（優先度: 中）**

- 読む: `maintenance/docs/static-analysis.md` の「大きくてもそのままにするもの」

## 触るファイル

- 変更: `skills/plugins/cicd/skills/diagnosing-actions/actions_report.py` — `classify_rollup` と、切り出す関数
- 変更: `skills/plugins/cicd/skills/diagnosing-actions/tests/test_actions_report.py` — 下の「先に足すテスト」
- 変更: `maintenance/docs/static-analysis.md` — 判定の記録を 1 行（アンブレラ側）

## 決定事項・注意点／落とし穴

| 決定                                                             | 理由                                                                          |
| ---------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| ファイルは分けない                                               | 取得 → 整形 → 出力の段階が並ぶ 1 つの目的のスクリプトで、責務は混ざっていない |
| 直すのは `classify_rollup` だけにする                            | ほかの関数は複雑度 20 以下で、読んで直す理由が見つかっていない                |
| `RollupSummary` の形は変えず、繰り上げの候補は関数の中だけで持つ | `notes_from_rollup`・`collect_pr_target` に影響させない                       |

変えてはいけない動作:

- 繰り上げの条件は「`failed_actions` が空で、cancelled がある」。Actions 以外の失敗が同時にあっても繰り上げる。
- run か job を特定できない cancelled は、繰り上げずに `cancelled` に残す。並び順も入力の順のまま。
- `failed`・`error` は `failure` に直し、`timed_out`・`startup_failure`・`action_required` はそのまま残す。
- Actions の URL が無い失敗と、知らない conclusion は `external_failures` に入れる。
- conclusion も state も空のとき、status が未完了か空なら `pending` に入れ、それ以外（`completed` など）はどこにも数えない。
- `items` がリストでないとき、要素が辞書でないときは無視する。

### 先に足すテスト

直す前のコードで通ることを確かめてから始める。

- Actions 以外の失敗と cancelled が混ざる（繰り上がる）
- cancelled だけで、URL の無いものが混ざる（無いものは残る）
- Actions の URL がある `ERROR`（`failure` に変わる）と `TIMED_OUT`（そのまま残る）
- URL の無い失敗、知らない conclusion
- 空の status、conclusion が空の `completed`

`state` が `PENDING`・`EXPECTED` の外部チェックが `pending` に入るテストも足す。これだけは直す前のコードでは失敗する。

### 完了の確認

- `actions_report.py` のテストが通る（プラン作成時は 8 件成功）。`skills/plugins/cicd/skills/diagnosing-actions/` で `uv run --no-project --with pytest pytest -q tests`。
- `just analyze` で、`classify_rollup` と切り出した関数の認知的複雑度がどれも 15 以下になる。

## ルール更新ポイント

- `maintenance/docs/static-analysis.md`: 「大きくてもそのままにするもの」に `actions_report.py` を足す（直した後の行数と、分けない理由）。
- `SKILL.md` は使い方が変わらないので触らない。

## 進め方

- **実行主体**: コードとテストは、[gemini-helium-adoption の Step 1](gemini-helium-adoption/01-check-and-verify.md) の比較で agentflow（agy コア）が書いた差分から、メインのエージェントが 1 つ選び、手直しして取り込む。使える差分が無ければメインのエージェントが書く。記録と「完了の確認」はメインのエージェントが行う。
- 比較の 4 回が終わるまで、このプランのコードの変更を先に入れない（題材が無くなる）。
- **TODO化**: テスト・整理・`PENDING` の修正を、まとめて `skills` の中で 1 コミット。記録は、アンブレラのポインタ更新と同じコミットに入れる。
- [cline-adapter-split.md](cline-adapter-split.md) とは独立で、どちらを先にしてもよい。

## 計画との差分

- コードとテストは取り込み済み（2026-12-20、`skills` の cac8f4b。agentflow の helium `medium` の差分を手直し無しで使った）。テスト 14 件が成功し、`classify_rollup` と切り出した関数の認知的複雑度は最大 14、ファイルは 1,197 行。
- コードを先にコミットしたので、`maintenance/docs/static-analysis.md` への記録は単独のコミットにした。

## 完了記録

- **完了範囲**: テストの追加、`classify_rollup` の整理、`PENDING`・`EXPECTED` の数え方の修正（`skills` の cac8f4b）、「大きくてもそのままにするもの」への記録。
- **検証結果**: テスト 14 件が成功。`just analyze` で、`classify_rollup` と切り出した関数に認知的複雑度 15 超の指摘は無い。
- **計画との差分**: 上の「計画との差分」のとおり。
