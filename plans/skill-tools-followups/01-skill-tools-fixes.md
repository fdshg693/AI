---
type: Plan Step
---

# Step 1: `tools/skill-tools` 本体の修正

## やること

- Windows で、ロックを取る前にロックファイルを読み書きする処理をやめる（`file_lock.py` と `events.py` の 2 か所）。
- `--version` を、`pyproject.toml` が無い導入でも動くようにする。
- README の導入手順の近くに、`GITHUB_TOKEN` の案内を 1〜2 行足す。

## 読むべきファイル

優先度高:

- `tools/skill-tools/skill_tools/file_lock.py` 全体、`skill_tools/projects/events.py` の `_try_lock`・`_unlock`・`_append_lock` — 直す処理と、待ち方の違い
- `tools/skill-tools/skill_tools/feedback/versions.py` の `cli_version` — checkout では `pyproject.toml`、無ければメタデータを見る処理が既にある
- `tools/skill-tools/skill_tools/cli/__init__.py` の `tool_version` と、それを使う `cli/help_doc.py`
- `tools/skill-tools/AGENTS.md` の末尾、`CHANGELOG.md` の冒頭 — 版の上げ方と書式

優先度中:

- `tools/skill-tools/tests/test_projects_events.py` の `_APPEND_MANY` と `test_concurrent_appends_keep_every_line` — ロックのテストの手本
- `rg "exclusive_file_lock" tools/skill-tools/skill_tools` — 影響する呼び出し元（`install/state.py`、`projects/ledger.py`）

## 触るファイル

- 変更: `tools/skill-tools/skill_tools/file_lock.py`、`skill_tools/projects/events.py`
- 変更: `tools/skill-tools/skill_tools/cli/__init__.py`、`tests/test_cli.py`
- 新規: `tools/skill-tools/tests/test_file_lock.py` — 複数プロセスで取り合っても失敗しないこと
- 変更: `tools/skill-tools/README.md`、`CHANGELOG.md`、`pyproject.toml`
- 生成: `tools/skill-tools/docs/cli-reference.md` — 冒頭に版が入る。作り直すのはアンブレラの pre-commit なので、`tools` にその差分が残ったら追加でコミットする

## 決定事項・注意点／落とし穴

- **空のファイルに 1 バイト書く処理は消すだけでよい**。Windows では、ファイルの終わりより後ろもロックできる。スクラッチのコピーで両方から消して試し、イベントは 4 プロセス×50 件を 3 回とも 200 行、`exclusive_file_lock` は 4 プロセス×50 回で失敗 0 件だった。
- **ロックする位置（先頭の 1 バイト）は変えない**。古い版の `skill-tools` と同時に動いても排他が効くようにする。
- **2 つのロックは統合しない**。`exclusive_file_lock` は待ち、`_append_lock` は約 2 秒で諦めて警告にする。待ち方の違いは意図したもの。
- `exclusive_file_lock` は Windows で 1 秒おきに 10 回試すと失敗する（`LK_LOCK` の仕様）。長く待たされると失敗しうるが、今回は変えない。テストはロックを持つ時間を短くし、この上限に当たらないようにする。
- **`tool_version` は `cli_version()` を呼ぶ形にする**。同じ判定を 2 か所に書かない。版が分からないとき（`None`）は `unknown` と出し、例外にしない。
- `cli/__init__.py` から `tomllib`・`project_root` の import が不要になるかを確かめて消す。
- `GITHUB_TOKEN` の案内には、未認証の上限が 60 回/時であることと、環境変数で渡すことを書く。詳しい説明は `docs/safety.md` と `docs/index-and-search.md` にあるので繰り返さない。

確かめ方:

- `uv run pytest` で `tests/test_projects_events.py`・`test_file_lock.py`・`test_cli.py`・`test_help_doc.py`・`test_changelog.py` が通る。
- wheel で入れた状態の確認: `uv tool run --no-cache --from ./tools/skill-tools skill-tools --version` が版を出す（editable でない一時環境で動く）。`tools/skill-tools/build/` が残り、git にも無視されないので、確認後に消す。修正前に `FileNotFoundError` になることも先に見ておく。

## ルール更新ポイント

- `CHANGELOG.md` に、ロックと `--version` のそれぞれで版の見出しと `### Fixed` を足す（パッチを 1 つずつ上げる）。README だけのコミットは書かない。
- `file_lock.py` の docstring に「ロックの前に読み書きしない。Windows では他プロセスがロックしたバイトの読み取りが失敗する」と残す。

## 作業単位

- [x] ロックの修正とテスト（`file_lock.py`・`events.py`）
- [x] `--version` の修正とテスト
- [x] README の `GITHUB_TOKEN` の案内
- [x] アンブレラで `tools` のポインタを更新

## 進め方

メインのエージェントがそのまま進める。登録済みツールの変更なので、コミット前に [changing-skills-and-tools](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md) で下流を確かめる。
