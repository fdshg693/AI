# Step 2 の検証結果（2026-12-23）

- skill-tools のテスト: 929 件成功、2 件失敗、2 件 skip。失敗は下の既存の問題だけ。
- local source と GitHub source（テストの fake、`templates` はサブモジュール）で同じ一覧になる。GitHub source の一覧が読む blob は、`repo-templates.yaml` と `template.toml`（1 テンプレート 1 回）だけ。
- 実リポジトリ: `templates list` に 11 件出る。配るファイルの一覧は、11 件とも `check_template_versions.py` の `distributed_files` と一致した。
- 実際の埋め込み API で `index build`（188 件、うちテンプレート 11 件）を行い、`index search --kind template -q "実装プランを書いて進める"` の 1 位が `plans` になった。
- `templates/core/tests`: 25 件成功（glob の判定例を追加した後）。

## 今回の変更と関係しない既存の問題

変更前のコードでも、Windows で次の 2 件が失敗する。

- `test_index_entries.py::test_tool_entry_uses_the_readme_for_lexical_text_only`: テストが README を CRLF で書き、LF と比べている。
- `test_projects_events.py::test_concurrent_appends_keep_every_line`: 並行して追記すると、`_append_lock` の `lock_file.read(1)` が `PermissionError` になる。
