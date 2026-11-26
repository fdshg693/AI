---
type: Plan Step
status: implementing-done
---

# Step 3: 入口・境界・検査を揃える

## やること

`templates/core/applied-quiz/` の入口（AGENTS.md / CLAUDE.md / README.md）を、Step1 のガイドと Step2 の記入例に合わせて書き直す。decisions に境界の一文を足し、他の隣接説明は食い違うときだけ直す。検査を通し、入口からリンクだけで典型タスクに着手できることを確かめる。

## 読むべきファイル

**入口の形を確認するため（優先度: 高）**

- 読む: `templates/.claude/skills/template-create/SKILL.md` の手順6〜8 — AGENTS.md の節順、150行以内、導入先向けコマンドとテンプレート置き場向けコマンドの書き分け、README に書くもの、隣接 README への境界の一文、登録
- 読む: `templates/core/practice-review/AGENTS.md` と `templates/core/practice-review/README.md` — 入口と人間向け説明の分け方、サンプル表、編集時の節。練習レビューの手順と状態値は写さない
- 読む: `templates/core/decisions/AGENTS.md` の冒頭と `templates/core/decisions/README.md` の冒頭 — 境界の一文を足す位置。`status` の表は触らない
- 読む: `templates/starter/decisions-web-service/STARTER.md` と `templates/starter/check_starters.py` の extended の検査 — `extended: [AGENTS.md]` は、core の全行がスターター側に同じ順で含まれることを要求する。`--sync` は extended を上書きしない
- 読む: Step1 の書式ガイドと活動ガイド、Step2 の `templates/core/applied-quiz/references/` のパス一覧 — サンプル表のリンク先。本文をサンプル表に再掲しない

**完成条件を確認するため（優先度: 高）**

- 読む: `templates/.claude/skills/template-review/SKILL.md` の手順2〜3と評価基準1〜10 — 完了は、inspect のリンク切れ・到達不能・`TODO:`・常時ロード150行の条件を満たし、典型タスクを入口から辿って着手できること

**既存の境界文を確認するため（優先度: 中）**

- 読む: `templates/core/learning-template/README.md` の applied-quiz の一文
- 読む: `templates/README.md` の「core の中身」にある applied-quiz の1行
- Grep: カレントを `templates/` にして `rg -n "applied-quiz" -g "*.md" -g "!core/applied-quiz/**" -g "!plans/**"` — 境界の一文が既にある場所。`core/applied-quiz/` の一致は開かない

## 触るファイル

### 置き直す

- `templates/core/applied-quiz/AGENTS.md` — 目的、場面からガイドへの表、不変条件、サンプル表、編集時の節、導入先固有の運用。サンプル表の各行は Step2 の記入例へのリンク
- `templates/core/applied-quiz/CLAUDE.md` — `@./AGENTS.md` と、役割分担のコメント
- `templates/core/applied-quiz/README.md` — 何のテンプレートか、対象、含まれるもの、導入手順、同梱スクリプト。エージェント向けの規則は書かず AGENTS.md へリンクする

### 境界の一文

- `templates/core/decisions/README.md` — 組み立て途中の判断メモは `applied-quiz` の練習の記録であり、この採否台帳ではない、という一文を足す
- `templates/core/decisions/AGENTS.md` — 同じ一文を、目的の直後に足す。エージェントは作業時に README を読まないため
- `templates/starter/decisions-web-service/decisions/AGENTS.md` — core に足した一文を、同じ順で含める。導入先固有の追記は残す
- `templates/core/learning-template/README.md` — 既存の一文を、できあがった4活動の説明と照合し、食い違うときだけ直す
- `templates/core/practice-review/README.md` — 同上
- `templates/README.md` — 「core の中身」の applied-quiz の1行だけを、同上の条件で直す

ガイドと lint は、入口を書いていて表の不足が見えたときだけ、Step1 と同じ組で直す。アンブレラの `README.md` は編集しない。

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                         | 理由                                                                                                     |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| 新しい問題を始めるときの初期状態（答えは空、判断ファイルは置かない）は、AGENTS.md のサンプル節に1行で書く                                                                                    | Step2 は完成状態の記入例だけを置く。初期状態の見本を増やすと、書き方が同じファイルが増える               |
| AGENTS.md は150行以内。経緯と導入手順は README に置く                                                                                                                                        | template-create 手順6。入口は作業のたびに読まれる                                                        |
| 導入先の検査コマンドは `uv run applied-quiz/lint_applied_quiz.py applied-quiz`。テンプレート編集時は `uv run core/applied-quiz/lint_applied_quiz.py --examples core/applied-quiz/references` | 手順6。同じコマンドを両方の顔で書かない。カレントは `templates/`                                         |
| プレースホルダの印は、Step1 の書式ガイドが決めたものだけを、README の導入手順に一覧する                                                                                                      | 手順4。記法は `{name}`                                                                                   |
| 典型タスクは「土曜の店頭について、動くまとまりの問題を1つ出す」                                                                                                                              | 評価基準の手順3。入口から、その活動のガイドと記入例だけを辿って着手できれば完了                          |
| applied-quiz 用の `starter/` は作らない。`temp/design` と `docs/` は触らない                                                                                                                 | 概要の決定事項。移し替えプランも、このステップで作らない。触るスターターは decisions の既存1ファイルだけ |
| decisions の `status` の表は変更しない                                                                                                                                                       | 足すのは境界の一文だけ。台帳の値を増やすと、練習の記録と採否が混ざる                                     |

## ルール更新ポイント

- `templates/core/applied-quiz/AGENTS.md` を、このテンプレートの入口の正本として書き直す。不変条件の各行は、Step1 のガイドへのリンクで終える。
- `templates/core/decisions/AGENTS.md` と `templates/core/decisions/README.md` に、組み立て途中の判断メモは applied-quiz 側である、という一文を足す。同じ一文を `templates/starter/decisions-web-service/decisions/AGENTS.md` にも、core と同じ順で含める。
- `templates/core/learning-template/README.md`、`templates/core/practice-review/README.md`、`templates/README.md`（「core の中身」の1行）は、4活動の説明と食い違う文だけを直す。
- `plans/AGENTS.md` とアンブレラの `README.md` は更新しない。

## 進め方

- **実行主体**: メインのエージェント。評価基準の判定は、このステップの中で行う（別のレビュー依頼に分けない）。
- **TODO化**: 「入口3ファイル」「decisions の境界の一文とスターターへの追従」「検査と典型タスク」の3項目（1項目＝1コミット）。最後の項目は、カレントを `templates/` にして次を実行し、エラー0かつ inspect の完了条件を満たして終える。

```bash
uv run core/applied-quiz/lint_applied_quiz.py --examples core/applied-quiz/references
uv run .claude/skills/template-review/scripts/inspect_template.py core/applied-quiz
uv run starter/check_starters.py
```

崩した一時ファイルで lint が失敗することは、Step1 で確認済みなら繰り返さない。Step1 の記録がプランに残っていないときは、同じ確認をこの項目で行う。

## 計画との差分

`CLAUDE.md` は既に `@./AGENTS.md` と役割分担コメントだけだったので、文言は変えなかった。検査はファイルを変えなかったので、3つ目のコミットは作らなかった。詳細は [progress/03-entry-notes.md](progress/03-entry-notes.md)。
