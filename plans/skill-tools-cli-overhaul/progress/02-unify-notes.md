# Step 2 実装メモ

## CLI モジュールの再編

| 元                                            | 先                                                                                                                                                                                                                                                                       |
| --------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `cli/skills.py`（1348 行）                    | `skills_cmd.py`（グループのパーサーと表）・`skills_common.py`（版の列・managed entry・セレクタ）・`skills_install.py`（list・install）・`skills_manage.py`（installed・remove）・`skills_sync.py`・`skills_update.py`・`skills_adopt.py`（`--unmanaged` の走査と adopt） |
| `cli/fb_cmd.py`・`cli/fb_records_cmd.py`      | `cli/feedback_cmd.py`（add・list・resolve）                                                                                                                                                                                                                              |
| `cli/workflow.py`                             | `cli/workflows_cmd.py`                                                                                                                                                                                                                                                   |
| `cli/__init__.py` の `_run_all_projects` ほか | `cli/scoped.py`（`run_scoped`：1 スコープか `--all-projects` か、後処理の台帳 touch と lock 書き直し）                                                                                                                                                                   |

- ディスパッチは `arguments.command_key(args)` = `(args.command, args.<group>_command)` をキーにした表引き。`MUTATING_COMMANDS` も同じキーを使うので、改名すると `test_lockfile.py` の `test_mutating_commands_rewrite_the_lockfile`（パーサーで組んだキーが表にあるか）が落ちる。
- `projects report` は `report_cmd.py` のまま、`projects` のサブパーサーに足した。
- 実行ログのマスクは `feedback` で始まるコマンド行の `--text`/`--title`/`--note` だけを伏せる（他のコマンドの同名オプションは伏せない）。出力は `(group, verb)` の表（`index search`・`feedback list`）。表記は `[feedback text redacted]`・`[feedback list output redacted]` に改めた。
- 使われていなかった `_dispatch(compat_search=...)` を削除。

## テストの書き換え

- argv の旧名は機械置換（`"install-skills"` → `"skills", "install"` など）。コマンドを 1 語として剥がすヘルパー（`test_lockfile._run`・`test_link_install_cli._cli`・`test_projects_recording._skills`）はグループ+動詞の 2 語を扱うように直した。
- monkeypatch の差し替え先: `cli.SourceCache` → `cli.scoped.SourceCache`、`cli.skills.*` → 実際に名前を引くモジュール（`skills_common`・`skills_sync`・`skills_adopt`）。
- 追加: 旧名 14 個が `invalid choice` になること、`MUTATING_COMMANDS` の正負、0.17 のヘッダーの lock ファイルが `--check-lock` を通り `lock` でヘッダーだけ書き換わること、マスクの対象と非対象。

## 検証結果

- `uv run pytest tools/skill-tools/tests`: 715 passed, 4 skipped。`ruff check`・`ruff format --check` クリーン。
- `docs/commands.md` は Step3 で消すので本文は旧名のまま。他の docs からのアンカー（`lockfile.md#skills-sync---locked`・`projects.md#インストール数の集計projects-report`）だけ張り替えた（`test_docs_links.py` が緑）。
