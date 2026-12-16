# Step 1 実装メモ

## 分割結果（tools サブモジュールのコミット 6 本）

| 元                            | 分割先                                                                                                                                                                                                                                  |
| ----------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `install/installer.py`        | `state.py`（状態ディレクトリ・manifest の場所・プロジェクトロック・安全なパス）、`transaction.py`（journal・復旧・ファイル transaction）、`plan.py`（`InstallPlan`・`build_plan`）、`link_install.py`、残りはコピー配置・削除・版の記録 |
| `config/__init__.py`          | `model.py`・`paths.py`・`defaults.py`・`parse.py`・`load.py`・`sources.py`。`__init__.py` は外から import される名前の再エクスポートだけ                                                                                                |
| `install/store.py`            | `store_keys.py`（キー・`Referrer`・値型）、`store_links.py`（`install_links`・`link_entry_files`）、残りは `Store` クラス                                                                                                               |
| `install/manifest.py`         | `manifest_entries.py`（entry の生成）、`manifest_verify.py`（配置先の解決・drift 検査）、残りはスキーマ・検証・読み書き                                                                                                                 |
| `tests/test_hooks_install.py` | `test_hooks_install.py`・`test_hooks_update_remove.py`・`test_hooks_global.py`                                                                                                                                                          |
| `tests/test_link_install.py`  | `test_link_install.py`・`test_link_install_recovery.py`・`test_link_install_cli.py`                                                                                                                                                     |

## 実装中の判断

- `installer.py` から動かした名前の import は、再エクスポートを残さず全 importer を新モジュールへ書き換えた（`install/__init__.py` の遅延エクスポート表も追従）。`config` だけは計画どおり再エクスポートを残した（importer が 40 本近い）。
- monkeypatch の差し替え先を移した箇所: `installer.make_link_entry` → `link_install`、hooks の `installer.write_manifest` → `transaction`、`skill_tools.config.{project_root,pyproject_path}` → `config.paths`、`skill_tools.config.default_fb_path` → `config.defaults`（効くのは `_embedded_default_data` 経由。`config.model` 側を差し替えるとテストは失敗する）。いずれも旧の差し替え先に戻すとテストが落ちることを確かめた。
- テスト分割で共有が要るもの: hooks の複数エージェント用カタログは `tests/conftest.py` の `multi_agent_hook_catalog` フィクスチャへ移した。`env` フィクスチャと小さなヘルパーは、他のテストファイルの慣習（ファイルごとに `env` を持つ）に合わせて各ファイルに置いた。
- `docs/` は関数の所在を書いていないので変更なし。版は pre-commit の自動パッチバンプで 0.17.4 → 0.17.10。

## 検証結果

- 範囲: 表の 6 ファイルすべて。各コミットで `uv run pytest tools/skill-tools/tests` が緑（690 passed, 4 skipped。分割前と同数）、`ruff check`・`ruff format` もクリーン、`import skill_tools.cli` で循環 import なし。
- 計画との差分: 分割先のモジュール名を実装時に決めた（上表）。`installer.py` が 433 行で目安 400 をわずかに超える。
