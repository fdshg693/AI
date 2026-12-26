---
type: Plan Step
---

# Step 2: skill-tools の 3 件

## やること

1. フックの `destination`・`global_destination` が `"."` のとき、`IndexError` ではなく `ConfigError` にする。
2. 値の無い `meta:` を、`needs` でもカタログと同じく「meta なし」と読む。
3. フックの登録ファイルが型違いでも、`status` が `drifted` の行を出して続ける。同じ判定の、テストが薄い所も埋める。

## 読むべきファイル・実行推奨Grep

**直す場所を確かめるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/locations.py` の `is_reserved_state_path`。Grep: `is_reserved_state_path` — 呼び出しは `config/parse.py` に 2 か所、`install/manifest.py` に 2 か所
- 読む: `tools/skill-tools/skill_tools/needs/__init__.py` の `_metadata` と、`skill_tools/catalog/__init__.py` の `_parse_skill_document` — `meta` が `None` のときの扱い
- 読む: `tools/skill-tools/skill_tools/cli/status_cmd.py` の `_hook_disk`・`_changed_registrations`・`_document`
- 読む: `tools/skill-tools/skill_tools/hooks/registrars.py` の `RegistrationDocument._container`・`_events` — `InstallError` を投げる条件

**テストの形をそろえるため（優先度: 中）**

- 読む: `tools/skill-tools/tests/test_status_cmd.py` の `env` フィクスチャと `test_hook_drift_and_outdated`

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/locations.py`
- `tools/skill-tools/skill_tools/needs/__init__.py`
- `tools/skill-tools/skill_tools/cli/status_cmd.py`
- `tools/skill-tools/tests/test_config.py` — `test_hooks_destination_without_parts_raises_index_error` を `ConfigError` の確認に変える
- `tools/skill-tools/tests/test_needs.py` — `meta:` だけの例を、拒否の一覧から受け入れる側へ移す
- `tools/skill-tools/tests/test_status_cmd.py`
- `tools/skill-tools/pyproject.toml`・`CHANGELOG.md`

## 決定事項・注意点／落とし穴

| 決定                                                                        | 理由                                                                                                                                                                                  |
| --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `is_reserved_state_path` が、部分を持たないパスに `True` を返すようにする   | `"."` は `.skill-tools` を含むので「メタデータと重なる」が正しい。変わるのは `config/parse.py` の 2 か所だけで、`install/manifest.py` は手前の `_safe_relative` が `"."` を断っている |
| `needs` で許すのは `None` だけ。`meta: []`・`meta: text` は今までどおり拒否 | カタログの扱いと同じ。`or {}` で検査すると `[]` まで通る                                                                                                                              |
| 型違いの登録ファイルは、読めない登録ファイルと同じ文面の `drifted` にする   | `_changed_registrations` は、解析に失敗したファイルをすでにそう扱っている。新しい状態や文面を増やさない                                                                               |
| `hooks update`・`hooks remove` は変えない                                   | 書き換える側は、型違いのファイルを `InstallError` で断るのが正しい                                                                                                                    |

- `InstallError` になる型違いは、`{"hooks": []}` と `{"hooks": {"Stop": {}}}` の 2 種類（2026-12-26 に確認）。配列の中身が型違いのときは「見つからない」になり、すでに `drifted` になる。イベント名は、試すフックが実際に登録しているもの（`nested_rules` なら `CwdChanged` など）を使う。違うイベントでは、直す前でも `drifted` になる。
- 足す `status` のテストは、型違い 2 種類、JSON として壊れた `settings.json`、フックの一部のファイルだけが欠けた場合、`--offline` でのフック。一部のファイルの欠けには、2 ファイルを持つ `nested_rules` の kilo 版を使う。
- 挙動を変えるコミットごとに、パッチ版を手で上げて `CHANGELOG.md` に見出しを足す（`tools/skill-tools/AGENTS.md`）。

## ルール更新ポイント

- なし。

## 作業単位

- [ ] `destination: "."` を `ConfigError` にする
- [ ] 値の無い `meta:` を `needs` で受け入れる
- [ ] 型違いの登録ファイルを `drifted` にし、`status` のテストを足す。ポインタを更新する

## 進め方

- **実行主体**: メイン。
- 検証: 直す前のコードで新しいテストが落ちることを見てから直す。`uv run --package skill-tools pytest tools/skill-tools/tests`。
