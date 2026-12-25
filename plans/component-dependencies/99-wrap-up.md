---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [ ] skill-tools はサブエージェントを配れない。`proposing-flow` をスキルだけで入れると動かないが、それを宣言する項目も無い（計画時）
- [ ] Windows では、このプランと関係なく前から落ちるテストがある（Step 1）。`tools/skill-tools/tests` の `test_tool_entry_uses_the_readme_for_lexical_text_only`（改行が CRLF になる）と `test_concurrent_appends_keep_every_line`（同時追記で `Permission denied`）、0.31.0 で増えた `test_upstream.py` の 5 件（テストが CRLF で書いたファイルを LF のハッシュと比べる。動作の不具合ではない）、`maintenance/scripts/tests/test_upstream_docs_sync.py` の 7 件（期待値のパス区切りが `/`）
- [ ] `claude-code-memory` スキルの本文が、今は無い `configuring-settings` スキルを案内している（59 行目。`claude-settings` の旧名と思われる）（Step 2）
- [ ] `gh-pr` スキルは、GitHub の remote が無いリポジトリで読み込めず、fork からの PR 作成にも対応していない（Step 6。根拠は [progress/06-trial.md](progress/06-trial.md)）
- [ ] `review` スキルの本文が、今は無い `pr-check` スキルを案内している（`gh-pr` の旧名と思われる）（Step 6）
- [ ] `skill-tools --version` は、`git+https` で入れた版だと `pyproject.toml` が見つからず `FileNotFoundError` で落ちる（0.31.0 と 0.23.7 で確認。このプランより前から。この端末に入れてある版では起きない。`cli/__init__.py` の `tool_version`）（Step 7）
- [ ] GitHub source は未認証だと、`skills install` や `templates install` を数回試すだけで API の上限に当たる。`GITHUB_TOKEN` の案内は README に無い（Step 7）

## 完了記録

（最後のステップで書く）
