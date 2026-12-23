---
type: Plan Step
status: implementing-done
---

# Step 4: `--symbol` で定義の場所を引く

## やること

`pyinspect <name> --symbol <シンボル>` で、定義の場所（`パス:行`）とシグネチャを stdout に出す。大きいファイルを全部読まずに、必要な行だけ読めるようにする。

## 読むべきファイル・実行推奨Grep

- 優先度 高: Step 2 で作る `surface.py`、[`pyinspect_cli.py`](../../tools/pyinspect/pyinspect_cli.py) の `main`
- 優先度 中: [`test_cli.py`](../../tools/pyinspect/tests/test_cli.py) — stdout の契約のテスト

## 触るファイル

### 新規

- `tools/pyinspect/tests/test_symbol.py`

### 変更

- `pyinspect_core/surface.py` — 配布物全体からの定義の検索
- `pyinspect_core/inspect.py` — 取得してから検索する経路
- `pyinspect_core/config.py`・`__init__.py` — 終了コード 6（`__init__.py` が `EXIT_*` を公開している）、一致の上限
- `pyinspect_cli.py`、`tests/test_cli.py`、`README.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                            | 理由                                                                     |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| 1 件を 1 行で `パス:開始行-終了行: 種類 シグネチャ` の形で出す。パスの起点は今の索引のパスと同じ（出力先の設定に従う）で、`/` 区切り            | そのまま範囲を指定して Read できる                                       |
| `Session`・`Session.get`・`requests.sessions.Session`・`requests.Session` のどれでも受け付ける                                                  | エージェントが知っている形はまちまち                                     |
| 公開パス（`requests.Session`、`requests.Session.get`）は、Step 2 の再 export の対応で定義元に直してから探す。当たらなければ末尾からの一致で探す | 定義は `requests/sessions.py` にあり、末尾からの一致だけでは見つからない |
| 対象はモジュール直下の関数・クラス・代入と、クラスの中のメソッド・属性。関数の中の定義は対象外                                                  | 調査で引くのは API なので                                                |
| 大文字と小文字を区別する。あいまい検索はしない                                                                                                  | 結果を決定的にする。広く探すなら Grep でよい                             |
| 並びは、公開名、`_` を含むもの、テストの順。最大 50 件で、超えた件数は stderr に出す                                                            | 主な定義を先に見せる                                                     |
| 一致が無ければ終了コード 6 で、stdout は空。索引のパスを stderr に出す                                                                          | 「見つからない」と「失敗」を区別する                                     |
| `--import` とは同時に使えない（終了コード 2）                                                                                                   | 出力の契約が違う                                                         |

- stdout は UTF-8 で書く。Windows のパイプでは cp932 になり、シグネチャに ASCII 以外があると落ちる。
- 名前単位のロックを、検索が終わるまで持つ。途中で別のプロセスが `tree/` を置き換えるのを防ぐ。
- 実体が無いとき（metadata-only）は終了コード 4 で、stdout は空、索引のパスを stderr に出す。既定の動きと違うので README に書く。
- 速さのため、名前を含むファイルだけを解析する。ファイルの文字コードによってはバイト列の検索で漏れるので、ASCII 以外の名前では絞り込みをしない。
- 継承したメソッドは、定義したクラスでしか見つからない。`Child.method` が無く `Child` があるときは、`Child` の場所と基底クラスの名前を stderr に出す。
- `.py` と `.pyi` の両方にあれば両方を出す。
- 構文エラーで飛ばしたファイルがあれば、件数を stderr に出す。

## 実行中に判明した変更

- 種類は、シグネチャの先頭の語（`def`・`async def`・`class`・`variable`）で表す。索引の Public surface と同じ書き方。クラスの中の定義には `Session.get` のようにクラス名を付ける。
- シグネチャは 1,000 文字で切る。fastapi の `APIRouter.get` は型注釈に説明文が入っていて、そのままでは長すぎるため。超えるときは先に型注釈を省く。
- 別名での再 export しか無い名前（`from .x import Base as Root`）は、末尾からの一致でも見つからないので、最後にルートの公開名として探す。
- numpy の `ndarray` の検索は、解析中の GC を止めて約 6 秒から 3.5〜4.5 秒になった。
- 検索をロックの中で行うため、`run_inspect` のキャッシュの処理を `_inspect_locked` に分けた。Step 5・6 はここを変える。

## ルール更新ポイント

- `tools/pyinspect/README.md`: 「出力契約」に `--symbol` の例外、「終了コード」に 6 を足す。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 1 項目。
- **完了条件**: `fastapi --symbol APIRouter.get`、`beautifulsoup4 --symbol Tag.find_all`、`requests --symbol requests.Session` で、実際の定義の行が返る。numpy の `ndarray` の検索が、起動と通信を除いて 5 秒以内に終わる（読み取りと解析だけで約 2.6 秒かかる）。
- **ここで区切る場合**: Step 8 のうち、`--symbol`・`Public surface`・`--import` に関するスキルの修正を先に行う。今のスキルは「依存を入れないので失敗が本線」と書いており、誤りになるため。
