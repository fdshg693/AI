---
type: Plan Step
status: implementing-done
---

# Step 3: Linux で落ちるテストを直す

> [00-overview.md](00-overview.md) の続き。Step2 で失敗するテストが増えたら、このファイルの表に足す。

## やること

プラン作成時（2026-12-04）に WSL で `uv run pytest tests` を各 workspace メンバーで実行して失敗したものを直す。製品コードは Linux で正しく動いており、テストが Windows の前提で書かれているものが大半。製品コード側の不具合と分かったものだけ製品コードを直す。

| #   | 失敗                                                                                                                                                                | 見立て                                                                                                                                                                                                                                                                                                                                                                 | 直し方の方針                                                                                                                                                                                            |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | `tools/interactive-cli-wrapper/tests/test_cli_session_lifecycle.py`・`test_session.py` が収集エラー（`No module named 'winpty'`）                                   | `pytestmark = skipif(win32 以外)` はあるが、その前にモジュール先頭で `icw_core.session` → `winpty` を import している                                                                                                                                                                                                                                                  | `pytest.importorskip("winpty")` をモジュール先頭の import より前に置く、または import をテスト内へ移す                                                                                                  |
| 2   | `maintenance/scripts/tests/test_registered_cli_versions.py::...[icw]`                                                                                               | icw は Windows 専用（ConPTY）なのに、全 OS で CLI を import して版を確認している                                                                                                                                                                                                                                                                                       | Windows 専用ツールを Linux ではスキップする。Windows 専用であることの宣言をどこに持つか（`registry/repo-tools.yaml` に OS 欄があるか）を先に確認し、無ければテスト側のリストで持つ                      |
| 3   | `maintenance/scripts/tests/test_registered_cli_versions.py::...[aim]`、`tools/llm/aim/tests/test_models.py`（収集エラー: `tools/llm/aim/models.json` が無い）       | `models.json` は example だけをコミットする方針に変わったのに、テストが実体を読む（`test_committed_models_json_loads`）。さらに `aim_cli.py` が import 時に `MODELS_PATH` を読むので、editable でない `uv tool install` でも壊れる見込み。OS 非依存の不具合で、実体を作った端末では隠れていた                                                                          | 製品コード側の問題として扱う（import 時に読まない、`--version` は設定なしで動く）。テストは `models.json.example` を読む。Step1 で実体を作った後なので、再現確認は `models.json` を一時的に退避して行う |
| 4   | `tools/skill-tools/tests/test_hook_registrars.py::test_global_antigravity_entry_uses_absolute_path`                                                                 | 期待値が `python <path>` 固定。製品コードは Linux で `python3` を出す（正しい）                                                                                                                                                                                                                                                                                        | 期待値を `_python_command()` 相当で OS ごとに出し分ける                                                                                                                                                 |
| 5   | `tools/skill-tools/tests/test_status_cmd.py::test_all_projects_lists_projects_before_the_global_scope`（`source-mismatch` != `up-to-date`）                         | テストがグローバル設定を `tmp_path/appdata/skill-tools/` に置いている（Windows の配置）。Linux の解決先（`skill_tools/config/__init__.py` の `os.name` 分岐、279・295・354 行目付近）と食い違う                                                                                                                                                                        | テストの配置を製品コードの解決関数から取る。同ファイルの他テストがどうしているかを先に見る                                                                                                              |
| 6   | `tools/pyinspect/tests/test_wheels.py::test_import_requires_compatible_tag`                                                                                         | ホストのタグで wheel を選ぶ。テストは「manylinux の wheel は選ばれない」前提で、Linux ホストでは選ばれる                                                                                                                                                                                                                                                               | テスト内でホストのタグ集合を固定する（monkeypatch）か、期待値を OS で出し分ける                                                                                                                         |
| 7   | `tools/vscode-profiles/tests/test_apply.py::test_write_preserves_jsonc_and_backs_up_outside_the_profile`・`test_restore_reports_failure_when_backup_cannot_be_read` | バックアップ先は `vscode_profiles/apply.py` の `user_cache_dir()` で決まる。テストは `LOCALAPPDATA` だけを差し替えていて、Linux の `~/.cache`（macOS の `~/Library/Caches`）を隔離していない。**テスト実行で実ホームに書き込んでいる**。`LOCALAPPDATA` だけを差し替えるテストは失敗する 2 つ以外にもある（`test_apply.py` 355・432・471・495・521・572・616 行目付近） | `tests/conftest.py` の autouse fixture で全 OS のキャッシュ先をまとめて隔離する。実行後、`~/.cache/vscode-profiles/backups/`（既にテスト由来と思われる 7 フォルダがある）の中身をユーザーに確認して消す |

## 読むべきファイル

- 失敗の再現: 各メンバーのディレクトリで `uv run pytest -q tests`（`-x` を付けない）
- 1: `tools/interactive-cli-wrapper/icw_core/session.py`、`pyproject.toml`（`pywinpty; sys_platform == 'win32'`）
- 2・3: `maintenance/scripts/tests/test_registered_cli_versions.py`、`registry/repo-tools.yaml`、`tools/llm/aim/aim_cli/` の models 読み込み、`registry/local-configs.yaml`
- 4: `tools/skill-tools/skill_tools/hooks/registrars.py` の `_python_command`、同テストファイルの他のテスト
- 5: `tools/skill-tools/skill_tools/config/__init__.py`、`tools/skill-tools/tests/conftest.py` の `isolated_home`
- 6: `tools/pyinspect/pyinspect_core/` の wheel 選択（タグの取得元）
- 7: `tools/vscode-profiles/vscode_profiles/apply.py` の `user_cache_dir()`、`tests/conftest.py`
- Grep: `rg -n "appdata|APPDATA|LOCALAPPDATA" tools/*/tests tools/*/*/tests` — 同じ Windows 前提の隔離漏れが他のテストにも無いか

## 触るファイル

- `tools/interactive-cli-wrapper/tests/test_cli_session_lifecycle.py`・`tests/test_session.py`（変更）
- `maintenance/scripts/tests/test_registered_cli_versions.py`（変更）
- `tools/llm/aim/tests/test_models.py`（変更。製品コードの問題なら `tools/llm/aim/aim_cli/` も）
- `tools/skill-tools/tests/test_hook_registrars.py`・`tests/test_status_cmd.py`（変更）
- `tools/pyinspect/tests/test_wheels.py`（変更）
- `tools/vscode-profiles/tests/conftest.py`（変更。必要なら `tests/test_apply.py` も）

## 決定事項・注意点／落とし穴

- `tools`（1・3〜7）と umbrella（2・3 の maintenance 側）でコミット先が分かれる。`tools` 内でコミットしてからアンブレラでポインタを更新する
- skill-tools・pyinspect などツール本体を変えた場合は `meta.version` 相当の版上げ規約（`maintenance/docs/tool-conventions.md`・`changing-skills-and-tools` スキル）に従う。テストだけの変更なら版上げ要否を同スキルで確認する
- Windows・macOS でのテストが通り続けることは WSL からは確かめられない。出し分けの分岐は製品コードと同じ関数を使い、テスト独自の OS 判定を増やさない
- 7 はテストが実ホームに書いている。修正前にテストを何度も走らせない
- 6 は Python 3.13 のホストでしか落ちない。06 で CI を足すときは Python の版を `.python-version` に合わせる
- 2 について: `registry/repo-tools.yaml` に OS を書く欄は無い（プランレビューで確認済み）。Windows 専用ツールの一覧はテスト側で持つ

## ルール更新ポイント

- テストで OS 依存の場所（設定・キャッシュの置き場所、Python の起動名）を扱うときは、製品コードの解決関数から取り、環境変数は全 OS 分を隔離する、という規約を足す。置き場所は既存のテスト規約（`tools/AGENTS.md`・`maintenance/docs/tool-conventions.md`）を確認して決め、無ければ `tool-conventions.md` に節を足す

## 進め方

- **実行主体**: メインエージェント。修正は小さく互いに独立なので委任しない。
- **TODO化**: 表の 1 行 = 1 TODO = 1 コミット（同じツール内の 4・5 は 1 コミットにまとめてよい）。最後に workspace 全メンバーの pytest を再実行する TODO と、ルール追記の TODO。

## 実行中に判明した変更

詳細は [progress/03-test-fixes.md](progress/03-test-fixes.md)。

- 1: `test_screen.py`（OS 非依存）も収集エラーだった。`icw_core/__init__.py` の再エクスポートを遅延 import にした。Windows 専用テストは import 前に `pytest.skip(allow_module_level=True)`
- 2: テスト側のリストではなく、`DEFAULT_DIMENSIONS` を `icw_core/screen.py` に移して `icw --version` を Linux でも動くようにした（触るファイルに `icw_cli.py`・`icw_core/session.py`・`screen.py`・`README.md` が加わった）
- 3: aim は `models_config()`／`model_ids()` で初回利用時に読み、`--version` は `main()` 冒頭で早期分岐。テストは `tests/conftest.py`（新規）で example を読む
- 5: `test_all_projects.py` にも同じ `appdata` 前提があったので一緒に直した
- 7: macOS の `Path.home()` も隔離するため、autouse fixture で `HOME`／`USERPROFILE` も差し替えた
- ルールは `maintenance/docs/tool-conventions.md` に「テストの OS 依存」節として追記した
