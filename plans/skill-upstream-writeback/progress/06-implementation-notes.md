# Step 6 実装メモ

## 実装メモ

- README のコマンド表の `skills`・`hooks` 行の `upstream` は Step 1・4 のコミットで既に入っていたので、`tools` 行の `reinstall` とドキュメント一覧だけを足した。
- `docs/hooks.md` には Step 4 で `hooks upstream` の詳細が既に書かれていたので、要約は足さず、項目の末尾に `docs/upstream.md` へのリンクを 1 文足した。`docs/upstream.md` のフックの節は要点だけにして、詳細は hooks.md へリンクする。
- `tools/skill-tools/AGENTS.md` の docs 一覧にも `docs/upstream.md` を足した（計画の触るファイルには無かったが、他の docs と同じ扱いにするため）。
- `skill-tools-cli` スキルで、link 方式の「リンクしたスキルのファイルを編集しない（直すならコピーに戻してから）」が `skills upstream` の link 対応と食い違っていたので、「プロジェクト固有の編集ならコピーに戻す、source への修正なら `upstream`」に書き分けた。`tools` 節にも `editable` と `tools reinstall` を足した。
- 下流の `skill-dogfooding`（`requires_skills: skill-tools-cli`）は、このリポジトリ内で FB を記録として残す運用で、今回の判断順と食い違わないので変更しなかった。

## 完了記録

- 完了範囲: `tools/skill-tools/docs/upstream.md` の新規作成、README・AGENTS.md・`docs/hooks.md` の導線（tools サブモジュール 800603d。docs だけなので CHANGELOG なし、版は pre-commit が 0.28.1 にパッチバンプ）。`skill-tools-cli` スキルの description・`upstream` 節・`tools` 節・link 方式の記述・`feedback` 節・終了コード表・やらないことの改訂と `meta.version` 1.6.0（同 521fdc3）。
- 検証: `uv run pytest tools/skill-tools/tests/test_docs_links.py tools/skill-tools/tests/test_help_doc.py`（22 件成功）。`docs/cli-reference.md` は `help_doc --write` の出力と差分なし（版の見出しだけ pre-commit が更新）。両コミットの pre-commit（Prettier・skill index 検証・precommit check・commitlint）成功。
- 計画との差分: AGENTS.md の docs 一覧への追加と、link 方式の記述の書き分け（上の実装メモ）。プラン本文への影響は無い。
