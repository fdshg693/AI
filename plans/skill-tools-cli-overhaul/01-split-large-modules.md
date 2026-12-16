---
type: Plan Step
status: implementing-done
---

# Step 1: 600 行超えの非 CLI モジュールとテストの分割

> [00-overview.md](00-overview.md) の続き。挙動は一切変えない純粋なリファクタ。CLI 層（`cli/skills.py`・`cli/__init__.py`・`tests/test_cli.py`）は Step2 で作り直すので、ここでは触らない。

## やること

`tools/skill-tools/` で 600 行を超える次のファイルを、責務ごとのモジュールに分ける。目安は 1 ファイル 400 行以下。既存テストを無変更（import 先の追従だけ）で緑のまま保つ。

| ファイル                           | 行数 | 分割の目安（定義の並びから見た境界）                                                                                                                                                                                                                                                                                                                                   |
| ---------------------------------- | ---- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `skill_tools/install/installer.py` | 1140 | ① 計画（`InstallPlan`・`build_plan`・`resolve_install_target`・パス検証） ② transaction と journal・復旧（`_write_journal`・`recover_transaction`・`execute_file_transaction`・`_atomic_write_bytes`） ③ install/remove/link の実行（`execute_*`・`record_entry_versions*`）④ プロジェクト状態の場所（`manifest_path`・`uses_project_state`・`_project_install_lock`） |
| `skill_tools/config/__init__.py`   | 1110 | ① dataclass 群（`SkillToolsConfig` ほか） ② パス（`*_home`・`store_dir`・`events_path` 等） ③ 読み込みとマージ（`load_config`・`_merge_*`・`_load_yaml`） ④ 各キーのパーサー（`_parse_*`） ⑤ 既定ファイル・`initialize_user_config` ⑥ source 生成・CLI 上書き                                                                                                          |
| `skill_tools/install/store.py`     | 661  | ① キー・`Referrer`・`StoreEntry` ② `Store` クラス ③ `install_links`・`link_entry_files`                                                                                                                                                                                                                                                                                |
| `skill_tools/install/manifest.py`  | 640  | ① スキーマ検証（`_validate_*`・`validate_manifest`・`load_manifest`・`write_manifest`） ② entry の生成（`make_entry`・`make_link_entry`） ③ 配置先の解決と drift 検査（`verify_*`・`*_drift`・`unmanaged_paths`）                                                                                                                                                      |
| `tests/test_hooks_install.py`      | 640  | 観点（install / update・remove / 登録ファイル）ごと                                                                                                                                                                                                                                                                                                                    |
| `tests/test_link_install.py`       | 635  | 観点（link install / store 連携 / 復旧）ごと                                                                                                                                                                                                                                                                                                                           |

- `config/__init__.py` はパッケージの公開窓口として、外から import されている名前の再エクスポートだけを残す（外部の import 文を書き換えずに済む範囲で。書き換える方が単純なら書き換える）。
- 500〜600 行の `cli/status_cmd.py`・`source/__init__.py` は対象外（後で必要になったら別途）。

## 読むべきファイル・実行推奨Grep

**分割境界を決めるため（優先度: 高）**

- 読む: 上の表の 4 本体ファイル全体 — 内部関数同士の呼び出しと、モジュール変数（ロック・定数）の共有を確認
- Grep: `from \.\.install\.installer import|from \.installer import|installer\.` ・ `from \.\.config import|from skill_tools\.config import` — 外部から使われている名前の一覧（公開面）
- Grep（tests）: `monkeypatch\.setattr\(.*(installer|config|store|manifest)` — テストがモジュール属性を差し替えている箇所。分割で差し替え先が変わると黙って効かなくなる

**規約を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/docs/safety.md` — transaction・journal の不変条件（分割で順序を崩さない）

## 触るファイル

### 新規

- `skill_tools/install/` 配下の分割先モジュール（例: `plan.py`・`transaction.py`・`execute.py`・`state.py`・`store_links.py`・`manifest_verify.py`。名前は実装時に既存の命名に合わせて決める）
- `skill_tools/config/` 配下の分割先モジュール（例: `model.py`・`paths.py`・`load.py`・`parse.py`・`defaults.py`）
- `tests/` の分割先テストファイル

### 変更

- 上の表の 6 ファイル（中身を移し、残りを薄くする）
- これらを import している `skill_tools/` 内の各モジュール・テスト（import 先の追従のみ）

## 決定事項・注意点／落とし穴

- **monkeypatch の差し替え先**: テストが `installer._something` を差し替えている場合、関数を別モジュールへ移すと呼び出し側が新モジュールの名前を見るため差し替えが効かなくなり、テストは通るのに検査が空振りすることがある。移した関数の差し替えはすべて新しいモジュールを指すように直し、差し替えが効いていることをテストの失敗で一度確かめる。
- 循環 import: `config` と `install` は相互に参照しがち。分割後に `uv run --project tools/skill-tools python -c "import skill_tools.cli"` で確認する。
- 版: 内部リファクタだけなので CHANGELOG には書かない。`pyproject.toml` の版は pre-commit の自動パッチバンプに任せる（`tools/skill-tools/AGENTS.md` の規約）。
- Step2 と並行させない（Step2 も import 文を広く触るため、Step1 を先にコミットしきる）。

## ルール更新ポイント

- なし（構成の説明は docs に書いていない。`docs/safety.md` が関数名を挙げていれば、その名前の所在だけ直す）。

## 進め方

- メインのエージェントが実行。ファイル 1 本（とそのテスト追従）= 1 TODO = 1 コミット。各コミットで `uv run --project tools/skill-tools pytest tools/skill-tools/tests` を緑にする。

## 計画との差分

- 分割先は `install/{state,transaction,plan,link_install}.py`・`config/{model,paths,defaults,parse,load,sources}.py`・`install/{store_keys,store_links}.py`・`install/{manifest_entries,manifest_verify}.py`、テストは `test_hooks_{install,update_remove,global}.py`・`test_link_install{,_recovery,_cli}.py`。`installer.py` は 433 行（目安 400 をわずかに超えるが、コピー配置・削除の実行だけになったのでこれ以上割らない）。詳細は [progress/01-split-notes.md](progress/01-split-notes.md)。
