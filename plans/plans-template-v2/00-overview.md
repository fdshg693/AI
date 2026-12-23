---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-rules.md](01-rules.md) — ガイドと AGENTS.md を新しい運用に書き直す
- [x] [02-lint.md](02-lint.md) — lint を新しい書式に対応させ、テストを付ける
- [ ] [03-samples-and-release.md](03-samples-and-release.md) — 記入例と `threads` を合わせ、2.0.0 としてコミットする
- [ ] [04-rollout.md](04-rollout.md) — アンブレラの `plans/` を更新し、既存プランを移行する
- [ ] [99-wrap-up.md](99-wrap-up.md) — 気づいたことを報告し、このプランを削除してよいか聞く

# plans テンプレート 2.0.0 実装プラン - 概要

## 要件

`templates/core/plans` を 2.0.0 に上げ、次の問題を直す。

| 今の問題                                                   | 2.0.0 での扱い                                                                        |
| ---------------------------------------------------------- | ------------------------------------------------------------------------------------- |
| `snapshot/` がほとんど役に立たない                         | 廃止する。プランを書き終えたら 1 回コミットする                                       |
| ステップの状態が本文のチェックボックスにある               | 概要の frontmatter の `steps:` だけに書く                                             |
| ステップが長引いたときに、途中で止めにくい                 | 「作業単位」で小さく区切り、`paused` と「中断メモ」で止める。止める目安も決める       |
| 前提が崩れたときに、ステップを組み替えにくい               | 「組み替え」の手順を決める。前後でコミットし、概要に 1 行残す                         |
| 気づいたことが progress に埋もれ、読まれないまま削除される | 必ず置く最後のステップ `99-wrap-up.md` に集める。ユーザーに報告し、削除してよいか聞く |
| 後続の作業が残ると、プランを終わらせられない               | 必要な知見を別のプランに移し、元のプランは終わらせて削除する                          |

ルールで守れることはガイドに書き、機械で分かることは lint に足す。

### 対象外

- 概要の `status` の 6 つの値と、ラフプランの書式の変更
- 移行用スクリプトの作成（導入先は少なく、lint のメッセージと CHANGELOG の手順で足りる）

## 新しい書式

この節を Step 1〜3 の仕様とする。Step 1 でガイドに書いたら、以後はガイドを正本にする。

### ステップの状態

```yaml
---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-research-zipcloud-api: done
  02-api-client: paused
  04-form: todo # 組み替えで足した。番号は実行順を表さない
  99-wrap-up: todo
---
```

- キーは、ステップのファイル名から `.md` を除いたもの。ステップファイルの frontmatter は `type: Plan Step` だけにし、`status` は書かない。
- 値は 4 つ: `todo`・`in-progress`・`paused`（途中で止めた・外部を待っている）・`done`。
- 概要の `## 実装ステータス` は廃止する。各ステップの説明は今までどおり `## 実装ステップ` に書く。
- 単一ファイル完結プランも `steps:` を持つ。キーは自由な kebab-case で、最後は必ず `wrap-up`（例: `implement` と `wrap-up`）。

概要の `status` は今の 6 値のまま、`steps` と次のように対応させる。今の「2 つ目のファイルに手を付けたら in-progress」という遷移の基準は、この表に置き換える。

| `status`                   | `steps`                              |
| -------------------------- | ------------------------------------ |
| `planning-*`・`ready`      | すべて `todo`                        |
| `implementing-started`     | `todo` 以外があり、`done` はまだ無い |
| `implementing-in-progress` | `done` があり、全部ではない          |
| `implementing-done`        | すべて `done`                        |

### 作業単位（実装・調査ステップ）

```markdown
## 作業単位

- [x] API クライアントと DI 登録
- [ ] フォームへの組み込み
```

- 1 項目は 1 コミットで、どの項目の後で止めても壊れた状態にならないように切る。
- 5 項目を超えたら、ステップを分けることを考える。
- 前のステップの結果を見ないと決められないときは、項目の代わりに「Step N の後に決める」と書く。着手するときまでに項目にする。
- 今の「進め方」の TODO 化はここに移す。「進め方」には実行主体だけを書く。
- 単一ファイル完結プランでは、`steps` がこの役割を兼ねるので不要。

### 中断メモ（`paused` のときだけ置く。最後のステップには不要）

```markdown
## 中断メモ

- **済んだこと**: クライアントと単体テスト（`a1b2c3d`）
- **残り**: フォームへの組み込み
- **次にやること**: `Register.cshtml` の郵便番号欄に JS を読み込ませる
- **再開条件**: なし（すぐ再開できる）
```

再開するときに内容を本文へ取り込み、節を消して `in-progress` に戻す。古いメモは git に残る。

### 最後のステップ `99-wrap-up.md`

プランを作るときに必ず置く。単一ファイル完結プランでは、同じ 2 つの節を本体の末尾に置く。

```markdown
## 報告事項

- [x] zipcloud は障害時も HTTP 200 を返す（Step 1） → ルールに追記: `rules/external-api.md`
- [x] 住所の表記ゆれは未対応（Step 2） → 別のプランへ: [address-normalize](../address-normalize.md)
- [ ] 古い郵便番号データが残っている（Step 2）

## 完了記録
```

- `報告事項` は、実行中に気づいたことの受け皿。どのステップでも、気づいたその場で足す。progress には書かない。
- 扱いが決まった項目に `→` で行き先を書き、チェックを付ける。行き先は「報告のみ」「このプランで対応」「別のプランへ」「ルールに追記」「対応しない（理由）」。
- 何も無ければ、最後のステップで「なし」と書く。
- `完了記録` には、完了した範囲・検証結果・計画との差分を書く。`progress/99-completion.md` は廃止する。

### 組み替えの記録（組み替えたときだけ、概要に置く）

```markdown
## 組み替えの記録

- 2026-12-24 Step 2 が 2 レイヤーにまたがると分かり、`04-form` を分けた。組み替え前: `a1b2c3d`
```

## 新しい運用

### 書き終えたとき

レビューの指摘を直し、`status: ready` にして lint を通したら、プランのファイルだけをコミットする。これを初版とする。実行中に単一ファイルからフォルダ方式へ移すときも、移す前にコミットする。

### 途中で止めるとき

次のどれかに当たったら、今の作業単位を切りのよい所まで進めて止まる。

- 1 つの作業単位が 1 コミットに収まらなくなった
- 予定に無い作業単位を 2 つ以上足した
- 「触るファイル」に無いファイルを 3 つ以上変えることになった
- 同じ問題への修正を 3 回試しても直らない
- 会話の要約（コンテキストの圧縮）が起きた
- 別の端末・人・日付など、外部を待つことになった

止まるときは、中断メモを書いて `paused` にし、コードとプランをコミットする。続けてユーザーに、済んだこと・残り・提案（続ける／組み替える）を短く報告する。先に「最後まで進めて」と言われている場合は、コミットと組み替えを済ませて続けてよい。

### 組み替えるとき

1. 今の状態をコミットし、その hash を控える。
2. ステップを分割・統合・追加・削除・並べ替える。残りのステップは全面的に書き直してよい。
   - `done` のステップは変えない。やり直しは新しいステップにする。
   - 途中まで進んだステップは、済んだ範囲に縮めて `done` にし、残りを新しいステップにする。
   - 使った番号は再利用しない。実行順は `steps:` の並びで表すので、ファイル名の振り直しは要らない。
3. `## 組み替えの記録` に、日付・理由・変えたこと・手順 1 の hash を 1 行で書く。
4. lint を通し、プランだけをコミットする。

目的・利用者・対象外が変わるときは、組み替える前にユーザーに確認する。最後のステップに入った後で作業を足すときは、最後のステップを `todo` に戻す。

### 終わらせるとき（最後のステップ）

1. `報告事項` の全項目の行き先を決める。後続の作業は、要る知見を別のプラン（無ければ新しく作る）に書き写す。元のプランは消えるので、リンクで済ませない。
2. このプランに `depends_on` しているプランにも、要る知見を書き写し、`depends_on`／`blocks` の対を外す。後続のプランが終わるまで削除を待つ今のルールはやめる。
3. `完了記録` を書いてコミットする。
4. ユーザーに、できたこと・知っておくべきこと・別のプランに移したことを報告し、プランを削除してよいか聞く。返事を待つ間は、最後のステップを `paused` にする。
5. 了承を得たら、他のファイルからの参照を外し、プランを削除してコミットする。了承なしに削除しない。残すと言われたら `done` にし、残す理由を `完了記録` に書く。

`threads` に所属するプランは、4 で報告だけをして `done` にする。削除してよいかは、スレッドのクローズ時にまとめて聞く。

## 実装ステップ

1. [01-rules.md](01-rules.md) — 上の書式と運用をガイドに落とす
2. [02-lint.md](02-lint.md) — ガイドの書式を検査する
3. [03-samples-and-release.md](03-samples-and-release.md) — 記入例を lint に通し、版を上げて templates をコミットする
4. [04-rollout.md](04-rollout.md) — アンブレラに取り込み、既存プランを移し、pre-commit と CI で lint を動かす
5. [99-wrap-up.md](99-wrap-up.md) — 報告と削除の確認

1 → 2 → 3 → 4 → 99 の順。

## 主要な決定事項

| 決定                                                                         | 理由                                                                                                                                                                                                      |
| ---------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ステップの状態は概要の `steps:` にだけ書く                                   | 今はステップファイルとチェックボックスの 2 か所にあり、lint で食い違いを探している。1 か所なら食い違わない                                                                                                |
| キーは `step1` ではなくファイル名にする                                      | 何のステップか読めて、ファイルとの対応を検査できる。分割・追加しても番号を振り直さずに済む                                                                                                                |
| 概要の `status` の 6 値は変えない                                            | `threads`・`repo-plans` も参照している。`steps` との対応は lint で確かめられる                                                                                                                            |
| 作業単位のチェックボックスは本文に残す                                       | ステップの中の細かい進み具合で、ステップの状態とは別のもの。frontmatter に入れると読みにくい                                                                                                              |
| 報告事項は、最初から置く `99-wrap-up.md` に集める                            | progress は人が読まない前提の場所。最後に必ず開くファイルに書けば、報告から漏れない                                                                                                                       |
| progress は調査の生データと判断の詳細だけに絞って残す                        | 本文に置くと埋もれる情報の置き場は要る                                                                                                                                                                    |
| 組み替え前の hash を記録する                                                 | プランの全面改稿後も、前の版を `git show` ですぐ開ける。このリポジトリは merge commit でマージするので hash は変わらない。squash・rebase でマージする導入先では、マージ後に辿れなくなることをガイドに書く |
| プランに従う作業でのコミットは `plans/AGENTS.md` が指示する。push は含めない | エージェントは指示が無いとコミットしないことが多く、初版と組み替え前の状態が残らない                                                                                                                      |
| 版は 2.0.0                                                                   | 今まで通っていたプランが lint でエラーになる（`VERSIONING.md` の major）                                                                                                                                  |

## 変更/新規ファイル一覧

（`templates/` はサブモジュールなので 2 段階コミット）

### 新規

- `templates/core/tests/test_lint_plans.py`
- `maintenance/scripts/check/` の lint の呼び出しと、`maintenance/scripts/tests/` のテスト
- `templates/core/plans/references/postal-code-autofill/99-wrap-up.md`
- `templates/core/threads/references/planning/article-publish-state/99-wrap-up.md`

### 変更

- `templates/core/plans/`: `AGENTS.md`、`README.md`、`CHANGELOG.md`、`template.toml`、`lint_plans.py`、`guides/` の全ファイル（`rough-plan.md` は必要な場合だけ）、`references/`
- `templates/core/threads/`: `AGENTS.md`、`guides/thread-updating.md`・`thread-closing.md`、`references/planning/`、`CHANGELOG.md`、`template.toml`
- `templates/core/repo-plans/`: `guides/03-foundation.md`、`CHANGELOG.md`、`template.toml`
- `templates/core/README.md`
- アンブレラ: `plans/`（配布ファイルと既存プラン）、`skill-tools.templates.lock`、`.prettierignore`、`pyproject.toml`、`maintenance/scripts/precommit/__main__.py`、`.github/workflows/umbrella-check.yml`、`maintenance/docs/lefthook-automation.md`、`maintenance/plugin/skills/committing/SKILL.md`

### 削除

- `templates/core/plans/snapshot_plan.py`（アンブレラの `plans/snapshot_plan.py` は更新で消える）
- `templates/core/threads/references/planning/article-publish-state/progress/99-completion.md`
- アンブレラの `plans/*/snapshot/`

## ルール更新ポイント

- `templates/core/plans/guides/`・`AGENTS.md`（Step 1）: 新しい書式と運用の正本
- `templates/core/plans/CHANGELOG.md`（Step 3）: 2.0.0 の「導入先の作業」
- `maintenance/docs/lefthook-automation.md`（Step 4）: 足した pre-commit の検査
- `maintenance/plugin/skills/committing/SKILL.md`・`plans/AGENTS.md` の「導入先固有の運用」（Step 4）: プランに従う作業では、依頼が無くてもコミットすること

## 進め方

- **TODO化**: ステップごとに 1 つ。中の区切りは各ステップの「進め方」に従う。
- **このプラン自体の扱い**: 今の版（1.0.0）の書式で書き、Step 4 で他のプランと一緒に移行する。`snapshot/` は廃止が決まっているので取らず、着手前にプランをコミットして初版とする。そのため着手から Step 4 までは、「snapshot/ が無い」という lint エラーがこのプランに 1 件出る。
- **実行中に気づいたこと**は、今の版のうちから [99-wrap-up.md](99-wrap-up.md) の「報告事項」に書く。
