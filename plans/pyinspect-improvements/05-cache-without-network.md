---
type: Plan Step
status: implementing-done
---

# Step 5: 版ピンのキャッシュヒットで通信しない

## やること

`name==version` の実体がキャッシュにあれば、PyPI へ通信せずに索引を返す。取り直すための `--refresh` を足す。

## 読むべきファイル・実行推奨Grep

- 優先度 高: [`inspect.py`](../../tools/pyinspect/pyinspect_core/inspect.py) の `run_inspect`・`_release_from_snapshot`、[`cache.py`](../../tools/pyinspect/pyinspect_core/cache.py)
- 優先度 高: [`test_inspect.py`](../../tools/pyinspect/tests/test_inspect.py) の `test_cache_hit_*`・`test_over_size_cache_upgrades_when_cap_rises`・`test_later_import_skips_redownload` — 保つべき動き

## 触るファイル

### 新規

- `tools/pyinspect/tests/test_cache.py` — 通信が 0 回であることを `FakeSession.calls` で確かめる。yanked の更新も確かめる

### 変更

- `pyinspect_core/inspect.py` — 通信の前にキャッシュを見る経路。`run_inspect` が長いので、この機会に「キャッシュから返す」「取得して作る」に分ける
- `pyinspect_core/cache.py` — ピンした版に当たるキャッシュの検索
- `pyinspect_cli.py`（`--refresh`）、`README.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                 | 理由                                                                                                  |
| ------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| 通信を省くのは、版をピンしていて、実体の取得まで済んでいるときだけ                   | 版の省略時は latest の確認が要る。metadata-only は、上限の変更や wheel の追加で結果が変わる           |
| `--refresh` は PyPI の情報を取り直し、選ばれるファイルが同じならダウンロードはしない | 主な用途は yanked の状態の更新                                                                        |
| 通信したときは、ダウンロードの有無に関係なく `pypi.json` と取得日時を書き直す        | 今はキャッシュヒットだと古い `pypi.json` が優先され、通信しても yanked が更新されない（既存の不具合） |
| 版の省略時に通信が失敗しても、キャッシュで代用しない。手元にある版を stderr に出す   | 黙って古い版を latest として返さないため                                                              |

- **ピンした版では、`--refresh` を付けるまで、yanked の状態と、あとから追加された wheel に気づかない。** 索引に、PyPI の情報を取得した日時を書く。日時は `pypi.json` に保存し、無い古いキャッシュでは「不明」とする。
- キャッシュのフォルダ名は PyPI の表記なので、`1.0` と `1.0.0` は文字列では一致しない。`packaging` の `Version` で比べる。版として読めない名前（作業用のフォルダなど）は飛ばす。
- キャッシュから返すときも、これまでと同じロックを取る。
- `--import` を付けたときは、使う wheel が手元にあれば通信しない。無ければ通常の経路に進む。純 Python の wheel は、読む用のものをそのまま使える。
- 今の Status の `Reason` は、キャッシュヒットでも `downloaded` と出る。使ったファイル名とサイズだけを書く形に直す。
- 起動の約 0.8 秒の内訳は未調査。`python -X importtime` で測り、`requests` の読み込みが主な原因なら、通信するときまで遅らせる。そうでなければ触らない。

## 実行中に判明した変更

- 取得日時は、索引の Status に `PyPI checked`（UTC）として書く。`pypi.json` のキーは `checked_at`。日時が無ければ、索引のほかの表記に合わせて `(unknown)` と書く。
- metadata-only のキャッシュは再利用をやめ、通信のたびに作り直す。以前は、通信しても yanked や理由が更新されなかった。
- `--import` で手元の wheel を使うのは、`.complete` に記録した名前のものだけ。取得の中断で、途中までのファイルが `wheels/` に残ることがあるため。
- 手元にある版の案内は、版の省略時だけでなく、`--refresh` やピンした版の取得に失敗したときも出す。
- 起動時間: pyinspect 自身の読み込み約 0.22 秒のうち、約 0.14 秒が `requests` だった。通信するときまで読み込まないようにした。Python 自体の起動に約 0.25 秒かかり、これは残る。
- `inspect.py` は、`_inspect_offline`（キャッシュから返す）、`_inspect_locked`（取得して作る）、`_reuse_tree`（両方が使う索引の書き直し）に分けた。Step 6・7 はここを変える。

## ルール更新ポイント

- `tools/pyinspect/README.md`: 「取得の方針」に、通信を省く条件と `--refresh`。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「キャッシュの経路」「起動時間の計測」の 2 つ。
- **完了条件**: ネットワークを使えない状態で `requests==<取得済みの版>` が終了コード 0 で終わる。PyPI 側が yanked に変わったあと、版の省略時と `--refresh` で索引の `Yanked` が変わる。既存の `test_cache_hit_*` が通る。
