---
type: Plan Step
status: implementing-done
---

# 02. `index search` の横断検索と `--kind`

## やること

`index search` が全種類をまとめて順位付けし、結果に `kind` を付ける。`--kind` で種類を絞れるようにする。0.23.0 として出す。01（0.22.0）は `search_index` の対象をスキルの行に固定しているので、それを種類の指定に置き換える。

## 読むべきファイル・実行推奨Grep

パスは `tools/skill-tools/` から。

**順位付けと結果の形を確認するため（優先度: 高）**

- 読む: `skill_tools/index/search.py` — BM25・RRF・同点のときの並び
- 読む: `skill_tools/cli/index_cmd.py` — 出力と、`_check_results_in_catalog` の照合
- 読む: `tests/test_cli_index.py` — JSON・表の期待値と、カタログに無い結果の警告

**記録への影響を確認するため（優先度: 中）**

- Grep: `search output redacted` — run log で検索結果を伏せる処理がコマンド単位であること

## 触るファイル

- 変更: `skill_tools/models.py` — `SearchResult` に `kind` と種類ごとの付加情報
- 変更: `skill_tools/index/search.py` — 種類での絞り込みと、`(kind, ID)` による同点処理
- 変更: `skill_tools/cli/index_cmd.py` — `--kind`、JSON・表の出力、カタログとの照合、ヘルプ
- 変更: `tests/test_index_search.py`・`tests/test_cli_index.py`・`tests/test_cli.py`。共通の fixture はツール 3 件入りの `repo-tools.yaml` を必ず作るので、既存の検索テストにもツールの行が混ざる。1 位がスキルである前提のテストは `--kind skill` を付けるか期待値を直す
- 変更: `pyproject.toml`・`CHANGELOG.md` — 0.23.0
- 生成: `docs/cli-reference.md` — `python -m skill_tools.cli.help_doc --write docs/cli-reference.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                             | 理由                                                                                 |
| ------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ |
| `--kind` は繰り返し指定できる（`--kind hook --kind tool`）                                       | 「スキル以外」を 1 回で探せる                                                        |
| JSON は今のキーを残し、`kind` を足す。スキル以外では `tool`・`plugin`・`status` を `null` にする | 今の `tool` は対応 AI ツールの意味で、CLI ツールの名前ではない。流用すると取り違える |
| ツールの行には `install`、フックの行には `agents` を足す                                         | 次に打つコマンドを決めるのに要る                                                     |
| 表には `kind` 列を `score` の次に足す                                                            | 横断の結果では最初に見る情報。列の位置が変わることは CHANGELOG の Changed に書く     |

- **既定の結果が変わる**。`--kind` を付けずに使っている側には、フックとツールが混ざる。CHANGELOG に明記し、リポジトリ内の呼び出し側は 03 で直す。
- **`--kind skill` の結果が今と一致すること**を、同じデータでの順位とスコアの比較でテストする。絞り込みを順位付けの後に置くと崩れる。
- **短い行が上に来やすい**。BM25 は短い文書を優遇するので、説明だけのフックが長いスキルより上に出ることがある。下の検証で偏りを見て、目立つ場合だけ、種類ごとに順位を付けてから統合する方式を検討する。先回りして重みは入れない。
- カタログとの照合は、結果に含まれる種類のカタログだけを、build と同じ読み方で読む。種類ごとに判定し、読めない種類だけ `inSourceCatalog` を `null` にする（今は 1 つの失敗で全件が `null` になる）。配布を止めたフックは「今のカタログに無い」と扱う。
- 対象の種類が 0 件のときは、エラーではなく空の結果を返す。

## 計画との差分

- 検証は 12 件中 11 件で期待した項目が上位 5 件に入り、短い行への偏りも無かったので、順位付けの方式は変えていない（[検証結果](progress/02-search-verification.md)）。
- 同点のときの種類の順は、スキル・フック・ツール。
- GitHub source での `index build` の所要時間は、API の回数制限で計測できず、03 の検証に移した。

## ルール更新ポイント

- `tools/skill-tools/CHANGELOG.md`: 0.23.0 に Added（横断検索・`--kind`）と Changed（既定の対象、表の列）を書く。インデックスの作り直しは 0.22.0 に記載済み。

## 進め方

- **実行主体**: メイン。
- **TODO 化**: 1 コミット（`tools/` の中）。
- **検証**: `uv run --directory tools/skill-tools pytest`。実データのインデックスで、答えの分かっている検索を 3 種類それぞれ 3 件ほど試す（例: 「応答が終わったら通知したい」→ `notify`・`stop_alert`、「PyPI の配布物の中身を読みたい」→ `pyinspect`）。期待した項目が上位 5 件に入ること、スキルを探す検索で上位が短い行に占められないことを見る。結果は `progress/` に残す。
