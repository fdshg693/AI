---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-guides-and-lint.md](01-guides-and-lint.md) — 4活動のガイドと検査を置き直す
- [ ] [02-references.md](02-references.md) — ベーカリー店頭の記入例を書く
- [ ] [03-entry-and-register.md](03-entry-and-register.md) — 入口・境界・検査を揃える

# applied-quiz を4活動のテンプレートとして置き直す

方針の経緯は [rough/01-restart.md](rough/01-restart.md)。実装の正本はこのフォルダの詳細プラン。パスはアンブレラのルートから書く。コマンドのカレントは `templates/`。

## 要件

- 複数の部分が同時に動いて、はじめて意味があるまとまりを、解く・読む・組み立てる・部品を掘る、の4活動で学ぶテンプレートにする。導入先のフォルダ名は `applied-quiz/`。
- 記入例の題材は、土曜のベーカリー店頭（カウンター、窯、受け渡し、電話注文が同時に動く）の1つ。システム設計の語は使わない。
- 学習リポジトリ全体、外で行った練習ログのレビュー、リポジトリの採否台帳は作らない。`temp/design` の移し替えと、単一概念の解説 `docs/` は対象外。

## 実装ステップ

1. [01-guides-and-lint.md](01-guides-and-lint.md) — 4活動のガイドと、それを検査する lint を置き直す
2. [02-references.md](02-references.md) — ベーカリー店頭を題材に、書き方の判断が違う記入例だけを書く
3. [03-entry-and-register.md](03-entry-and-register.md) — AGENTS.md / README と隣接テンプレートの境界を揃え、検査を通す

## 主要な決定事項

| 決定                                                                                                                                   | 理由                                                                                                                                    |
| -------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 置き直す場所は `templates/core/applied-quiz/`。新しいテンプレート名は作らない                                                          | `templates/README.md` と隣接テンプレートが、この名前で境界を既に書いている                                                              |
| 書式（frontmatter の `type` と `status`、必須の見出し、lint）は、template-create の雛形と practice-review の書式ガイドの書き方から取る | [rough/01-restart.md](rough/01-restart.md)。名前と見出しの一覧は、このプランに書かない                                                  |
| 現行の `templates/core/applied-quiz/` の本文は開かない                                                                                 | 同じラフプランが、現行を4活動の出来損ないとし、書式の見本にするなと決めている                                                           |
| `scaffold_template.py` は実行しない                                                                                                    | 対象フォルダが既にあり、スクリプトはそこで中止する                                                                                      |
| 記入例の題材は土曜のベーカリー店頭の1つ                                                                                                | ラフプラン。部分はカウンター、窯、受け渡し、電話注文                                                                                    |
| `temp/design` は移さない。移し替え用のプランファイルも作らない                                                                         | 移し替えはテンプレート完成後の別プラン。解説本文は書き替えない。相手のプランが無いので `blocks` は付けない                              |
| `docs/` に相当する単一概念の解説は活動に入れない                                                                                       | その形は learning-template の範囲                                                                                                       |
| applied-quiz 用の `starter/` は作らない。問題を自動で作るスクリプトも作らない                                                          | 機械的な作業は検査だけ。積み重なった運用例はこの依頼に無い。decisions の既存スターターだけは、AGENTS.md に足す一文の追従が要る（Step3） |
| `depends_on` / `blocks` / `order` は付けない                                                                                           | 依存する既存プランが無い                                                                                                                |

## 変更/新規ファイル一覧

各ファイルの役割と、実装前に読むものは各ステップにある。

### 置き直す

- `templates/core/applied-quiz/guides/` — Step1。現行のガイドを削除してから、活動4つと書式1つを書く
- `templates/core/applied-quiz/lint_applied_quiz.py` — Step1
- `templates/core/applied-quiz/references/` — Step1 でディレクトリごと削除し、Step2 で記入例を書く
- `templates/core/applied-quiz/AGENTS.md` / `CLAUDE.md` / `README.md` — Step3

### 境界の一文（Step3）

- `templates/core/decisions/README.md` と `templates/core/decisions/AGENTS.md` — 一文を足す。いま applied-quiz への境界は無い
- `templates/starter/decisions-web-service/decisions/AGENTS.md` — core の AGENTS.md に足した一文を、同じ順で含める
- `templates/core/learning-template/README.md`、`templates/core/practice-review/README.md`、`templates/README.md` の「core の中身」の1行 — できあがった説明と食い違うときだけ直す

## ルール更新ポイント

- Step1 の書式ガイドが、活動ファイルの規則の正本になる。lint の定数はそこと同時に更新する。`plans/AGENTS.md` は変えない。
- Step3 で `templates/core/applied-quiz/AGENTS.md` を入口の正本として書き直す。組み立て途中の判断メモが採否台帳ではないことは、`templates/core/decisions/README.md` と `templates/core/decisions/AGENTS.md` に一文ずつ書く。
- アンブレラの `README.md` は編集しない。applied-quiz の説明は `templates/README.md` の「core の中身」にある。

## 進め方

- **TODO化**: 実装ステータスの3項目を、そのまま1項目ずつ TODO にする。実行主体と、項目の中のコミット単位は各ステップの「進め方」に書く。
- **コミット**: `templates/` の変更と、このプラン（アンブレラの `plans/`）の更新は別コミットにする。`templates/` を先にコミットし、サブモジュールのポインタはアンブレラ側で更新する。
