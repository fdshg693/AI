---
type: Plan Step
---

# Step 99: 完了処理

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] 各端末に残る `.textgraph/`（旧索引）は、もう使わない。消してよいが、`.gitignore` の行を外すのは全端末で消した後（Step 1） → 報告のみ（この端末の 7 個も残っている）
- [x] ほかの端末では、`skill-tools.yaml` の `install_skills` に textgraph を足して `skill-tools skills sync` する（Step 5） → 報告のみ
- [x] `textgraph-git` で入れた旧版は `ignore_targets` を未知のキーとして止まるので、各端末で入れ直す（Step 1） → 報告のみ
- [x] 親リポジトリの無いリポジトリ（アンブレラ自身を含む）では、`..` でルートの外に出るリンクが、ディスクに無くても `external` になる。フォルダの浅い側へ動かして `../` の段数がずれた切れは、`check` の一覧に出ず、stderr の件数にだけ入る（Step 1）。動かした後の位置で gitignore の規則に当たるときも同じで、どちらも `fix --changed` は直さない（Step 3） → ルールに追記: `tools/textgraph/README.md` の「既知の制限」
- [x] `check --staged` でも gitignore の規則はディスクの `.gitignore` を読む。`.gitignore` の `git add` し忘れで通ったリンクは、CI で切れになる（Step 2） → 報告のみ（ディスクの規則を使うことは `tools/textgraph/README.md` に記載済み）
- [x] 差分なしの `fix` は、`./` の無いリンクをルート相対のパスに書き換える。textgraph では当たるが、ルート以外の文書では GitHub で開けない。`moved` は元のファイルからの相対で書くので問題ない（Step 3） → ルールに追記: `tools/textgraph/README.md` の「既知の制限」
- [x] `maintenance/scripts/tests/test_upstream_docs_sync.py` の 7 件が、Windows ではパスの区切り文字の違いで失敗する。textgraph とは関係なく、CI（Linux）の対象にも入っていない（Step 5） → 別のプランへ: [component-dependencies](../component-dependencies/99-wrap-up.md)（同じ項目が既にある）
- [x] Windows では、`commit -a` で版上げが起きると、check 段の並列の `uv run` が `.venv` のファイルを取り合って失敗することがある。`text-links-check` を外しても 3 回に 1 回起きた。既知の現象だが、単独で流しても起きる（Step 5） → ルールに追記: `maintenance/docs/lefthook-automation.md`
- [x] 実際のコミットでの確認は 20 回の予定に対して 8 回で、止まった例も誤検出もまだ無い（Step 5） → 報告のみ

## 完了記録

- **完了範囲**: 索引の廃止、差分への絞り込み、見出しリンクの検査、移動に合わせた `fix`、差分の `impact`、スキルと文書の書き直し、pre-commit・CI・スキル配布への接続。
- **検証結果**: 2026-12-24 に、全リポジトリの `check --recurse-submodules` が 0 件、textgraph のテスト 209 件と検査スクリプトのテスト 12 件が成功。本物のフックで、切れたリンクで止まり、壊れた textgraph では通ることを Step 5 で確認した。CI は push していないので、まだ走っていない。
- **計画との差分**: 実際のコミット 20 回分の確認を、ユーザーの指示で 8 回で打ち切った。8 回とも通過で、本物の切れで止まる例は実際のコミットでは見ていない。
