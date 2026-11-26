# Step3: 入口・境界・検査

## 計画との差分

- `CLAUDE.md` は、すでに `@./AGENTS.md` と役割分担のコメントだけだった。文言は変えていない。
- 検査と典型タスクはファイルを変えなかった。空のコミットは作っていない。
- Step1 のプランに、崩したファイルで lint が失敗した記録が無かった。リポジトリ外の一時コピーで `status` を `open` に変え、非0で終わることを確認してから、そのコピーは消した。

## 検証

カレントは `templates/`。

- `uv run core/applied-quiz/lint_applied_quiz.py --examples core/applied-quiz/references` — 7 files、エラー0
- `uv run .claude/skills/template-review/scripts/inspect_template.py core/applied-quiz` — リンク切れ0、フォルダ外リンク0、AGENTS.md から到達不能0、常時ロード 64 行、`TODO:` 0
- `uv run starter/check_starters.py` — 2 starters、エラー0
- 一時コピーの `quiz/saturday-storefront.md` の `status` を `open` にしたとき、終了コード 1。`applied-quiz-lint-scratch/quiz/saturday-storefront.md:3` で失敗した。コピーは削除済み。

典型タスク「土曜の店頭について、動くまとまりの問題を1つ出す」は、入口の場面表から `guides/solving.md`（42行）、その先の書式ガイドの「解く」、記入例 `references/quiz/saturday-storefront.md`（18行）を辿って着手できる。新しい問題は `status: unanswered` で、`## 学習者の答え` は置かない。

評価基準 1〜10 は、いずれも作業に支障がない。活動ガイド3つに同じ禁止文があるのは、場面のガイドを1つだけ開いたときにその禁止が読めるためで、書式の表は `guides/format.md` にだけある。

## 完了記録

- **完了範囲**: `core/applied-quiz/` の入口を4活動に合わせた。`decisions` の README と AGENTS.md、および `starter/decisions-web-service` の AGENTS.md に、組み立て途中の判断メモは採否台帳ではない、という一文を足した。learning-template、practice-review、テンプレート集 README の applied-quiz の1行を、4活動の説明に合わせた。
- **検証結果**: 上記の3コマンドがエラー0。崩した一時ファイルでは lint が失敗する。典型タスクは入口から着手できる。
- **計画との差分**: `CLAUDE.md` は変更なし。検査項目のコミットは無し。詳細は上記。
