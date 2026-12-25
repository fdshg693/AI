---
type: Plan Step
---

# Step 2: Windows で落ちるテストの修正

## やること

- `tools/skill-tools` の残り 7 件を、テスト側で直す。
- `test_upstream_docs_sync.py` の 7 件を、スクリプトが出力に書くパスの区切りを `/` に揃えて直す。

2026-12-25 に Windows で実行した結果: `skill-tools` は 8 件失敗・1254 件成功（うち 1 件は Step 1 で直る）、`test_upstream_docs_sync.py` は 7 件失敗・5 件成功。

## 読むべきファイル

優先度高:

- `tools/skill-tools/tests/test_upstream.py` — 落ちる 5 件（`test_file_changed_only_here_is_written_back`、`test_already_equal_file_is_only_recorded`、`test_new_file_needs_include_new`、`test_global_scope`、`test_link_entry_is_written_back_and_the_store_re_recorded`）が編集に使う `write_text` と `_sha`
- `tools/skill-tools/tests/test_index_entries.py` の `test_tool_entry_uses_the_readme_for_lexical_text_only`
- `tools/skill-tools/tests/test_hooks_upstream.py` の `test_patch_maps_paths_to_the_modules`
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` の `print_report` 周辺（`Diff folder`・`Index`・`Bundles` を出す行）と、`_bundle-NN.txt` の中身を書く `write_bundles`
- `maintenance/scripts/tests/test_upstream_docs_sync.py` の `box.diff` と `{diff}` を使う期待値

優先度中:

- `rg "Diff folder|_bundle-|_index.tsv" maintenance` — 出力を読んでいる側が無いか

## 触るファイル

- 変更: `tools/skill-tools/tests/test_upstream.py`、`test_index_entries.py`、`test_hooks_upstream.py`
- 変更: `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` — 標準出力と `_bundle-NN.txt` の中身に書くパス
- 変更: `maintenance/scripts/tests/test_upstream_docs_sync.py`

## 決定事項・注意点／落とし穴

- **`skill-tools` の 7 件は本体を変えない**。`write_text` が Windows で改行を CRLF に変えるのが原因なので、テストが書くファイルを LF に固定する（`newline="\n"` か `write_bytes`）。ハッシュの期待値を OS で分けない。
- **patch のテストは `--patch <ファイル>` で保存する形も確かめる**。標準出力を受け取る今の確認は残し、受け取った文字列はバイト列で保存する。これで、実際に使う経路が Windows で当たることも押さえられる。
- **`refresh_and_diff.py` はスクリプト側を直す**。今は 1 行の中で `\` と `/` が混ざる（`...\diff\demo/`）。出力はエージェントが読んで Git Bash に渡すこともあるので、`/` に揃える。要約するサブエージェントが読む `_bundle-NN.txt` の中身も同じにする（テストも照合している）。ファイルを開くのに使うパスは変えない。
- Linux では出力も期待値も変わらない。
- テストだけのコミットでも、pre-commit が `tools/skill-tools/pyproject.toml` のパッチ版を上げ、`docs/cli-reference.md` も作り直される。`tools` に差分が残ったら追加でコミットする。

確かめ方:

- `tools/skill-tools/tests` の全件が Windows で通る。1 本で約 3 分かかるので、テストファイルを 3〜4 組に分けて同時に走らせる。
- `uv run pytest maintenance/scripts/tests/test_upstream_docs_sync.py` の 12 件が通る。

## ルール更新ポイント

- なし。テストと表示だけの変更なので、`CHANGELOG.md` にも書かない。

## 作業単位

- [ ] `tools/skill-tools` のテスト 7 件
- [ ] アンブレラで `tools` のポインタを更新
- [ ] `refresh_and_diff.py` の表示と `test_upstream_docs_sync.py`

## 進め方

メインのエージェントがそのまま進める。Linux での確認は CI に任せる（push はユーザーの指示があってから）。
