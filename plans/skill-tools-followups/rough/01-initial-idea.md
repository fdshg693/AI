---
type: Rough Plan
status: promoted
---

# skill-tools とスキルの細かい不具合の修正 ラフプラン

## 何がしたいか（ざっくり）

部品どうしの依存の明示と一括導入（`component-dependencies` プラン、2026-12-25 完了、プランは削除済み。最終版は `6a0dc6a`）の途中で見つかり、範囲外なので直さなかったものをまとめて直す。互いに独立しているので、どれから始めてもよい。

## 直すもの

### `tools/skill-tools`

1. **`skill-tools --version` が落ちる**
   - `git+https` で入れた版で `FileNotFoundError` になる（0.31.0 と 0.23.7 で確認）。editable で入れた版では起きない。
   - 原因: `skill_tools/cli/__init__.py` の `tool_version` が `pyproject.toml` を読む。wheel にはこのファイルが入らない（`locations.py` の `project_root` の説明にもある）。
   - 案: `importlib.metadata.version("skill-tools")` を使う。`docs/cli-reference.md` の生成（`cli/help_doc.py`）も同じ関数を使うので、checkout では `pyproject.toml` を優先する。editable のメタデータは、版を上げても入れ直すまで古いため。
2. **README に `GITHUB_TOKEN` の案内が無い**
   - GitHub source は未認証だと API の上限（60 回/時）があり、`skills install` や `templates install` を数回試すだけで当たって途中で止まる。設定すると通る。
   - 今の案内は `docs/safety.md`・`docs/index-and-search.md` と `--help` だけ。README の導入手順の近くに 1〜2 行足す。`registry/device-setup.yaml` に書くべきかも見る。
3. **Windows で落ちるテスト（8 件）**
   - `test_index_entries.py::test_tool_entry_uses_the_readme_for_lexical_text_only` — 改行が CRLF になる
   - `test_upstream.py` の 5 件 — テストが CRLF で書いたファイルを LF のハッシュと比べる。動作の不具合ではない
   - `test_hooks_upstream.py::test_patch_maps_paths_to_the_modules` — 出力した patch を `write_text` で保存して `git apply --check` すると失敗する。CRLF が疑わしいが未確認。`--patch <ファイル>` で保存した patch も Windows で当たらないなら、本体の不具合
   - `test_projects_events.py::test_concurrent_appends_keep_every_line` — 4 プロセスの同時追記で `Permission denied`。ロックの取り方（`skill_tools/projects/events.py`）が原因なら本体の不具合

### `maintenance/scripts`

4. **Windows で落ちるテスト** — `tests/test_upstream_docs_sync.py` の 7 件。期待値のパス区切りが `/`

### `skills`

5. **今は無いスキルの案内**（`meta.version` も上げる）
   - `plugins/cc-knowledge/skills/claude-code-memory/SKILL.md` 59 行目の `configuring-settings` → `claude-settings`（`requires_skills` は既に `claude-settings`）
   - `plugins/coding/skills/review/SKILL.md` 82 行目の `pr-check` → `gh-pr` と思われる
6. **`gh-pr` が使えない場面がある**
   - `SKILL.md` が読み込み時に `gh repo view` などを実行するので、GitHub の remote が無いリポジトリではスキル自体を読み込めない（試して確認）。
   - `pr-create.py` は `gh pr create --head <branch>` を呼ぶ。fork から出すときに要る `<user>:<branch>` の形にしない（コードと `gh pr create --help` からの判断。実際の fork では試していない）。
   - この 2 点と、開いているリポジトリしか見ないことが、`oss-notes` テンプレートの同梱から外した理由。直しても、メモと clone を別のリポジトリに置く `oss-notes` にそのまま同梱できるわけではない。

## 迷っている点

- 6 の fork 対応は使う場面があるか。無ければ「対応していない」と本文に書くだけにする。
- 5 と同じ、本文だけに残る古いスキル名を検査できるか。リンクではないので `textgraph` では見つからない。

## 次にやること

1. 3 の `hooks upstream --patch` と同時追記が、本体の不具合かを確かめる。
2. 6 の fork 対応をどうするか、ユーザーに確認する。
3. [plan-writing.md](../../guides/plan-writing.md) の形で詳細プランに整理する。1・2・5 は小さいので、先に直してもよい。
