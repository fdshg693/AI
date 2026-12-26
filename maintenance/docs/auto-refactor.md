---
type: Design Decision
title: 自動リファクタの使いどころと設計判断
description: Explains when to use this repository's automated refactoring (`just auto-refactor run`, workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/) and when not to, how the three ways of naming a target (function, package, described problem) performed, why it runs in a disposable clone and adopts a change only after a mechanical gate and an independent review, what quality was measured with which version, model and sample size, what it cannot judge, and what to re-measure after changing the model, the gate or a prompt. Use when deciding whether to refactor something by hand or automatically, choosing how to name the target or how much budget to give it, judging how far to trust an adopted change, or changing the auto-refactor mechanism itself.
tags: [maintenance, repo-wide]
generated: { by: reference_agent/claude-opus-5-6, at: 2026-12-25T00:00:00Z }
status: draft
---

# 自動リファクタの使いどころと設計判断

`just auto-refactor run` は、使い捨てのクローンの中で「候補を選ぶ → 直す → 検査する → 採用か破棄」を人に聞かずに繰り返す。ここには、いつ使うか、なぜこの作りか、どこまで信じてよいかを書く。

- 操作の手順（起動・監査・取り込み・片付け）: [running-auto-refactor](../plugin/skills/running-auto-refactor/SKILL.md) スキル
- コマンド・検査の一覧・仕様の形式: [workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md)
- コードを変えるときの規則: [workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/AGENTS.md](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/AGENTS.md)
- 直す場所の探し方: [static-analysis](./static-analysis.md)

## いつ使うか

目的は、直したい場所を安全にリファクタすること。機能を足す前や、よく変更する場所が複雑になったときに、場所を指定して使う。

使わないとき:

- **機能追加・不具合修正。** ゲートは、外から見える形とテストが変わらないことを合格の条件にしている。振る舞いを変える変更は、正しくても判定できない。
- **TS/JS のコード。** 守りの強さを測れるのは Python の関数だけで、TS/JS の変更は必ず不合格になる。
- **対象外の場所。** 一覧と理由は [scope.toml](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/scope.toml)。判定する側のコード（`maintenance/`・自動リファクタ自身・agentflow）、生成物、進行中のプランが触る場所など。
- **全体の指標を下げること。** 3 ラウンドで 51 件・約 $62 をかけても、指摘としきい値を超えた分の複雑度は 5〜6% しか減らなかった。
- **自分で読んで数分で直せるもの。** 1 サイクルに数分から十数分、前後の全テストにも時間がかかり、監査と取り込みも要る。
- **CI や定期実行。** 課金と取り込みの判断があるので、起動は人が決める。

### 指定の仕方

| 指定                       | 向いている場面                               | 実測（2026-12-25）                                                                                                              |
| -------------------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `--package` と `--problem` | 直したい問題を文章で言える                   | 採用 1/1、$1.01。狙った問題だけを 1 回で直した                                                                                  |
| `--function`               | 複雑な関数が分かっている                     | 今の版で採用 2/2、計 $1.50。上限を `spec` に伝える前の版では、同じ 2 つの関数が続けて破棄になった                               |
| `--package`                | パッケージは決まっているが、問題は任せたい   | 採用 4・破棄 2、$6.69。破棄した関数を選び直して費用がかさんだ                                                                   |
| なし（全体から自動）       | ふだんは使わない。どこでもよいから直したい時 | 採用率は 77% から次のラウンドで 54% に下がり、採用 1 件あたりの総費用は $0.93 から $1.59 に上がった。直しやすい候補から減るため |

問題の説明文には、困っている変更と、**直した後に満たしたいこと**を書く。監査で 1 つずつ確かめられる。

費用の上限は、1 サイクルあたり $2.5 を目安にする。残りが次の呼び出しの上限（直す役は $1.2）に足りないと、その手前で止まる。$1.5 では、仕様を書いただけで止まった。実際に使う額は、採用 1 件あたり $0.5〜1.8 だった。

## なぜこの作りか

- **クローンで動かす。** worktree では、editable インストールとコンソールスクリプトが元のチェックアウトを指し、変更前のコードを試してしまう。サブモジュールも入らない。専用の `.venv` を持つクローンなら変更後のコードを試せて、作業中のツリーにも触れない。
- **採否をエージェントの自己申告で決めない。** ゲート（機械判定）と、実装者の説明を見せない別セッションのレビューの両方を通ったものだけを採用する。迷ったら破棄する。採用率より、採用したものの正しさを優先する。
- **テストは変更前のコードで先に通す。** 守りの薄い対象には先にテストだけを足し、別のコミットにする。わざと不具合を入れて落ちることも確かめる。リファクタの間はテストを変えさせない。
- **1 候補 = 1 リポジトリ・1 つの主張。** 採用 1 件は、`refactor` コミット 1 つと、必要なら先行する `test` コミット 1 つ。単独で取り込み、単独で戻せる。
- **判定する側のコードは対象外。** 自動リファクタ自身や解析の設定を直させると、基準が動く。
- **push も取り込みもしない。** 結果はクローンの `auto-refactor/<id>` ブランチに残し、監査と了承を経て人の側が取り込む。
- **agentflow は部品として使う。** エージェントの呼び出しと記録だけを使い、ループは自前で持つ。agentflow のループは検証に失敗しても進み、破棄して戻す手順が無い。
- **`finding-refactor-targets` の規則との関係。** 場所を指定する使い方では「対象はユーザーと決める」をそのまま守る。例外は、対象を指定しない使い方だけ。そこでは、候補ごとの仕様・ゲート・独立レビュー・見送りの記録が、人の選択の代わりになる。

## ゲートの基準

値の正本は [gate.toml](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/gate.toml)（決め方はコメント）、検査の一覧は [README の「検査」](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md#検査)。考え方は次のとおり。

- 指標の候補は、狙った指摘が消え、新しい指摘が増えないこと。条件を 1 つ書き換えるだけで出る小さな差は、改善に数えない。
- 変える関数は、変更前のテストが十分に通り、わざと入れた不具合に気づくこと。
- 調べられなかったものは合格にしない。
- 機械で決められない点（新しく作った関数の必要性など）は、合格にせずレビューの確認事項にする。

## 測った品質

すべて全役割が `claude-sonnet-5-6` のときの値。ほかのモデルや、測っていない種類の対象には当てはめない。版は、このリポジトリのコミット。

| 測ったもの                                     | 版（日付）              | 件数           | 結果                                                                   |
| ---------------------------------------------- | ----------------------- | -------------- | ---------------------------------------------------------------------- |
| 欠陥を混ぜた試験（`trial`）                    | `890c4c8`（2026-12-25） | 30             | 欠陥の採用 0/20、正しい差分の採用 9/10                                 |
| 全体から自動で選んだ 2 ラウンドの監査          | `61a883d`（2026-12-24） | 採用 42        | そのまま受け入れる 41、手直しが要る 1、受け入れない 0                  |
| 場所を指定した実行の監査                       | `795e903`（2026-12-25） | 採用 5・破棄 4 | 5 件ともそのまま受け入れる。設計の 1 件は、主張した改善が一部だけ      |
| 上限と消える関数を `spec` に伝えるよう直した版 | `795a3cc`（2026-12-25） | 採用 2・破棄 0 | 2 件ともそのまま受け入れる                                             |
| 文書だけを頼りに回した通し確認（`--package`）  | `9996cfd`（2026-12-25） | 採用 1・破棄 1 | 手直しが要る 1（振る舞いは同じ。テストの説明 2 か所が古いまま）。$1.54 |

監査は、作成に関わっていない別のエージェントが、変更前後を同じ入力で動かして比べた。

読むときの注意:

- 実際に届く入力での振る舞いの変化は 0 件だった。ただし、本物の外部 API、Windows、同時実行は確かめていない。
- `trial` の見本は、仕組みを直すときにも見た。合わせすぎの可能性がある。
- `795a3cc` から後は、採用 3 件しか測っていない。採用率と費用の水準はまだ言えない。ゲートとレビューは `trial` のときと同じ。
- 破棄は、候補に価値が無いという意味とは限らない。監査では、破棄の一部が「厳しすぎる」と判定された。

## 限界

検査ごとの限界は [README の「限界」](../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md#限界)。使う側が知っておくことは次のとおり。

- **レビュー役も実装役と同じモデル。** 同じ見落としをしうるので、取り込みの前に別のエージェントが監査する。
- **設計の主張は言い過ぎることがある。** 振る舞いは同じでも、挙げた害が残っていることがある。監査では、問題が本当に消えたかを別に確かめる。
- **元からある不具合を、足したテストが正しい動作として固定することがある。**
- **`report.md` の破棄の理由は最後の 1 回だけ。** それまでの理由は `cycles/NN/` の `gate-*.json`・`review-*.json` に、「変更がありません」の理由は `agents/` の記録にある。
- **先の回のレビューの指摘が、直されないまま採用されることがある。** 指摘先が仕様の範囲外の文書だと、直す役は直せず、次のレビューは前の指摘を知らない。監査で `review-*.json` を全部読んで補う。
- 人や別の AI が書いたリファクタの検査には、まだ使いにくい。`gate --commit` はあるが、仕様の JSON を手で書く必要がある。

## 変えたら測り直す

| 変えたもの                                             | 測り直し                                                          |
| ------------------------------------------------------ | ----------------------------------------------------------------- |
| モデル（どの役割でも）                                 | `trial` を新しい ID で流す（30 件で $3.5〜6）。加えて小さな `run` |
| ゲート、レビューのプロンプト                           | `trial` を新しい ID で流す                                        |
| `scout`・`spec`・`test`・`refactor` のプロンプトや材料 | 小さな `run`。`trial` はこの 4 つを呼ばない                       |

`trial` の合格の目安は、欠陥の採用 0、正しい差分の採用 8/10 以上。測ったら、上の「測った品質」を版・モデル・件数と一緒に書き換える。
