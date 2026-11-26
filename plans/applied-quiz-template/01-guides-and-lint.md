---
type: Plan Step
status: implementing-done
---

# Step 1: 4活動のガイドと検査を置き直す

## やること

`templates/core/applied-quiz/` のガイドと lint を、4活動（解く・読む・組み立てる・部品を掘る）の規則として書き直す。現行の本文は開かず、削除してから書く。

## 読むべきファイル

**書式の取り方を確認するため（優先度: 高）**

- 読む: `templates/.claude/skills/template-create/SKILL.md` — 成果物の構成、1場面＝1ガイド、書式の表は1か所、lint は標準ライブラリのみで `path:line:` と非0終了、`--examples` で記入例を検査できること。手順1の再質問はしない（要件は概要にある）
- 読む: `templates/.claude/skills/template-create/assets/lint_skeleton.py` — 検査項目の種類（frontmatter、`type`、`status`、必須見出し、相対リンク、残ったプレースホルダ）。雛形の `TODO:` は残さない
- 読む: `templates/core/practice-review/guides/formats.md` — `type` と `status` の表を1つのガイドだけに置き、lint の定数と同期すると書いてある書き方。中のセッションや外国語の節は写さない
- 読む: `templates/core/practice-review/lint_practice_review.py` の docstring と「guides/formats.md の表と同期する」定数 — 定数の置き場所、`--examples`、エラー形式。関数本体は、同じ検査が要るときだけ読む

**境界の語を確認するため（優先度: 高）**

- 読む: `templates/core/learning-template/README.md` の冒頭 — 学習リポジトリ全体の形はこちら。単一概念の解説をこのテンプレートの活動に入れない理由の語
- 読む: `templates/core/practice-review/README.md` の冒頭 — 外で行った練習ログのレビューはこちら
- 読む: `templates/core/decisions/README.md` の冒頭と `templates/core/decisions/guides/decision-writing.md` の frontmatter — 採否台帳が使う `status` の所在。値の一覧は applied-quiz にコピーしない。組み立ての判断メモが、この台帳ではないとガイドに書くため

**完成条件の一部を確認するため（優先度: 中）**

- 読む: `templates/.claude/skills/template-review/SKILL.md` の評価基準 5・8・10 — 正本が1つか、規則が確認できる成果物で書いてあるか、lint が記入例と崩したファイルの両方で検査できるか

現行の `templates/core/applied-quiz/guides/`、`references/`、`lint_applied_quiz.py` の本文は読まない。

## 触るファイル

### 削除してから書く

- `templates/core/applied-quiz/guides/builds.md`
- `templates/core/applied-quiz/guides/formats.md`
- `templates/core/applied-quiz/guides/quizzing.md`
- `templates/core/applied-quiz/guides/spotlights.md`
- `templates/core/applied-quiz/guides/walkthroughs.md`
- `templates/core/applied-quiz/lint_applied_quiz.py`
- `templates/core/applied-quiz/references/` — ディレクトリごと削除する。中のファイルは開かない

削除はパスを指定して行う。新しいガイドのファイル名は、4つの活動と書式の場面から付ける。上の5つのファイル名を揃えて残す必要はない。`guides/` に他のファイルが残っていても、本文を開かず削除する。

### 新規

- `templates/core/applied-quiz/guides/` — 活動ごとに1ファイルと、書式の正本1ファイル。`type`・`status`・必須見出しの表は書式のファイルだけに書く
- `templates/core/applied-quiz/lint_applied_quiz.py` — その表と同期する定数。標準ライブラリのみ

このステップでは `AGENTS.md` / `CLAUDE.md` / `README.md` を編集しない。

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                     | 理由                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 活動フォルダは `quiz/`、`walkthroughs/`、`builds/`、`spotlights/`                                                                                        | ラフプランで決まっている。中のファイル名は書式ガイドで決める                                               |
| 解く活動は、動くまとまりの条件を出し、学習者が答える。聞かれた事実だけを別ファイルに残し、そのファイルへ答えを書かない                                   | ラフプラン。答えが混ざると、次に開いたときに先に出てしまう                                                 |
| 読む活動は、完成して動いているものを読み、質問する。学習者は組み立てない。基本は1本。派生は変える軸が1つだけで、差分だけを書く。基本の原稿は書き換えない | ラフプラン                                                                                                 |
| 組み立てる活動は、対話で一段ずつ作る。判断は学習者がする。決まる前の空の判断ファイルは置かない                                                           | ラフプラン                                                                                                 |
| 部品を掘る活動は、1つの部品を、それが動いている状況の問題で掘る。その部品だけ具体名にし、周りは役割の名前で書く                                          | ラフプラン                                                                                                 |
| 頼まれるまで、答えの本文を書かない、とガイドの禁止に書く                                                                                                 | ラフプラン。先に書くと学習者の文面が残らない                                                               |
| 組み立ての判断メモに、decisions の `status` を付けない                                                                                                   | 練習の記録であり、採否台帳ではない                                                                         |
| 1つの用語の説明を、活動の成果物にしない                                                                                                                  | ラフプラン。題材の分野はシステム設計に限らない                                                             |
| 書式の表を他のガイドや lint のコメント以外に重複して書かない                                                                                             | practice-review の書式ガイドと同じ。正本が分かれると検査と手順が食い違う                                   |
| `--examples` は、存在するファイルだけを検査する。まだ無い活動フォルダはエラーにしない                                                                    | Step2 は活動ごとに記入例を足し、そのたびに `--examples` を通す                                             |
| 崩したファイルでの失敗確認は、リポジトリの外の一時ファイルで行い、終わったら消す                                                                         | 出来損ないの記入例は Step1 で消している。`references/` は Step2 まで空でよい                               |
| Step1 のあと、入口のサンプル表は消した `references/` を指したままになる                                                                                  | 張り直すのは Step3。それまで `templates/core/applied-quiz` 全体を導入先モードで lint しない                |
| ガイドのファイル名は現行の5つに合わせない。ローカルの `temp/design/` から現行ガイドへのリンクは、移し替えプランまで切れたままでよい                      | 移し替えはこのプランの作業ではない。名前を現行に合わせると、出来損ないの形を残す。`temp/design` は開かない |

## ルール更新ポイント

このステップでは、テンプレート集のルールファイルも隣接テンプレートも更新しない。書式の正本は、ここで新規に書くガイドの1ファイル。

## 進め方

- **実行主体**: メインのエージェント。現行の applied-quiz をサブエージェントに要約させない（要約が書式の見本になる）。
- **TODO化**: 「現行のガイド・lint・`references/` を本文を開かず削除し、ガイドを書く」「lint と、一時ファイルでの成功・失敗の確認」の2項目（1項目＝1コミット）。カレントは `templates/`。
