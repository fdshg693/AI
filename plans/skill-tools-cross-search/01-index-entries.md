---
type: Plan Step
status: implementing-done
---

# 01. インデックスにフックとツールの行を足す

## やること

スキル・フック・ツールを共通の行（`kind`・ID・表示用パス・名前・説明・語彙検索用テキスト・種類ごとの付加情報）に変換し、`index build` が schema 3 のインデックスに書く。鮮度判定・ベクトルの再利用・検証も、この行を単位にする。

## 読むべきファイル・実行推奨Grep

パスは `tools/skill-tools/` から。

**行の形と再利用の条件を確認するため（優先度: 高）**

- 読む: `skill_tools/index/build.py`・`skill_tools/index/embedding.py` — 検証、`index_records_match`、再利用の順序（ID 一致 → hash 一致）
- 読む: `skill_tools/models.py` — `SkillRecord`・`HookRecord`・`record_to_index_row`
- Grep: `\["skills"\]|record_to_index_row|index_records_match|make_index` — スキル前提の箇所の洗い出し

**各カタログの読み方を確認するため（優先度: 高）**

- 読む: `skill_tools/hooks/catalog.py` の `load_hook_catalog`・`filter_hooks`
- 読む: `skill_tools/repo_tools/load.py` の `load_repo_tools`、`descriptions.py` の `resolve_description`

**テストの土台を確認するため（優先度: 中）**

- 読む: `tests/conftest.py`・`tests/test_index_search.py`・`tests/test_hooks_catalog.py`・`tests/test_repo_tools.py` — 偽の source とカタログの作り方

## 触るファイル

- 新規: `skill_tools/index/entries.py` — 3 種類のカタログを読み、共通の行の列を返す
- 変更: `skill_tools/models.py` — 共通の行の型。`record_to_index_row` を置き換える
- 変更: `skill_tools/index/build.py` — schema 3、行の検証、鮮度判定、サイズ上限の警告
- 変更: `skill_tools/index/embedding.py` — 共通の行を入力にし、再利用のキーを `(kind, ID)` にする
- 変更: `skill_tools/index/__init__.py`・`skill_tools/__init__.py` — 公開名
- 変更: `skill_tools/cli/index_cmd.py` — build が 3 種類を集める。完了メッセージに種類ごとの件数を出す
- 変更: `tests/test_index_search.py`・`tests/test_cli_index.py`・`tests/test_embedding.py`
- 新規: `tests/test_index_entries.py` — 未初期化のサブモジュール、カタログ無し、`install` だけの変更を含む

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                               | 理由                                                                                                                                                                         |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 行の配列のキーを `skills` から `entries` に変える                                                                                                                  | 中身がスキルだけでなくなる。schema 3 で一度に変える                                                                                                                          |
| `repo-tools.yaml`・`repo-hooks.yaml` の無い source は、その種類を 0 件として黙って続ける。あるのに読めないときは、原因を警告してその種類だけ飛ばし、終了コードは 0 | 登録パスが 1 つでも見えないと `load_repo_tools` はエラーになり、未初期化のサブモジュールがあるだけで起きる。`tools list`・`hooks list` の挙動は変えず、`entries.py` で受ける |
| 鮮度判定は、付加情報（`install`・`agents`・表示用パス）の変化も見る                                                                                                | 今の判定は本文と埋め込みの hash だけ。`install` だけを変えると、最大 7 日間、古いコマンドが結果に出る                                                                        |
| 埋め込みの入力は 3 種類とも今と同じ `name` と `description` の形にする                                                                                             | スキルのベクトルが変わらず、今の検索結果と比べられる                                                                                                                         |
| フックの語彙検索用テキストは、ID・説明・対応エージェント・`requires_tools`                                                                                         | フックに本文は無い。「codex 通知」のような語で当てるため                                                                                                                     |
| ツールの語彙検索用テキストは、名前・説明・`README.md`                                                                                                              | 同上。1 MiB の上限と警告はスキルと同じ                                                                                                                                       |
| フックの表示用パスは、先頭エージェントの `main` に当たるファイルの `source_path`                                                                                   | `main` は導入先でのパスなので、そのまま使うと存在しない場所を指す。`files` から `install_path` が一致する項目を引く                                                          |
| ツールの表示用パスは登録フォルダ                                                                                                                                   | `tools list` と同じにする                                                                                                                                                    |

- **説明が空のツールがありうる**（`description` の指定は任意）。名前だけで埋め込み、build を止めない。
- **飛ばした種類は、前回の行もインデックスから消える**。古い行を残すと、今のカタログと食い違う。警告に種類と原因を出し、直して `index build` し直せば戻ることを伝える。
- **鮮度判定で読むファイルが増える**。`index build` のたびにツールの README も読む。GitHub source では約 47 件の取得が増える（今はスキルの 137 件）。実装時に所要時間を測り、API の回数制限に備えて、トークンの設定を文書で案内する。
- 既存の利用者の手元には schema 2 のインデックスがある。検索は作り直しを促すエラー（終了コード 2）になる。今のメッセージで `index build` に誘導できることをテストで確かめる。
- `config show` はインデックスの source 情報だけを読む。`entries` への改名の影響は受けないが、旧 schema のときに `index: missing` と出る点は変わらない。

## 計画との差分

- 単独でコミットするため、`skill_tools/index/search.py` も変更した。順位付けの前にスキルの行だけに絞る。
- 行の項目名は `kind`・`canonicalId`・`path`（表示用）で、付加情報は行の直下に置く（スキル: `tool`・`plugin`・`status`・`files`、フック: `agents`・`requiresTools`、ツール: `install`）。
- 検証結果（local source、2026-12-20）: スキル 137・フック 14・ツール 24。初回 `embedded: 175`（6.9 秒）、2 回目は更新なし（2.5 秒）、`--force` は `reused: 175`。6 件の検索語で、スキルの順位・スコアは 0.21.0 と全件一致。GitHub source での所要時間は未計測（02 の検証に移した）。

## ルール更新ポイント

- `tools/skill-tools/docs/index-and-search.md` の更新は 03 でまとめて行う。このステップでは追記しない。

## 進め方

- **実行主体**: メイン。
- **TODO 化**: 02 とは別に、単独で 1 コミット（0.22.0）。先に `entries.py` とそのテストを書き、次に build・再利用を移す。
- **検証**: `uv run --directory tools/skill-tools pytest`。続けて一時的な `--index-path` に実データで build し、件数がスキル 137・フック 14・ツール 24（2026-12-20 時点）になること、2 回目が `reused` だけになることを確かめる（API キーが要る）。
