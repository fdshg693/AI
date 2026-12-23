---
type: Plan Step
status: implementing-done
---

# Step 1: 推奨パスの修正と、ファイルツリーの圧縮

## やること

単一ファイルのモジュールと名前空間パッケージでも、入口のファイルを推奨パスに出す。ファイルツリーはテストを畳み、大きいファイルを別の節に出す。

## 読むべきファイル・実行推奨Grep

- 優先度 高: [`index.py`](../../tools/pyinspect/pyinspect_core/index.py) の `recommended_paths`・`format_file_tree`・`render_index`
- 優先度 高: [`importer.py`](../../tools/pyinspect/pyinspect_core/importer.py) の `infer_modules` — 似た検出がもう 1 つある。新しい検出にまとめられるかを見る
- 優先度 中: [`test_index.py`](../../tools/pyinspect/tests/test_index.py) — `py.typed` を推奨する前提のテストが 3 件ある

## 触るファイル

### 新規

- `tools/pyinspect/pyinspect_core/layout.py` — パッケージのルートの検出、テストディレクトリの判定
- `tools/pyinspect/tests/test_layout.py`

### 変更

- `pyinspect_core/index.py` — 推奨パス、ツリーの圧縮、`Large files` 節、`Typed` の行
- `pyinspect_core/importer.py` — `top_level.txt` が無いときの推定を `layout.py` に寄せる
- `pyinspect_core/config.py` — 大きいファイルのしきい値と件数
- `tests/test_index.py`、`README.md`（出力契約、ファイル構成）

## 決定事項・注意点／落とし穴

| 決定                                                                                                | 理由                                                                                                               |
| --------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| パッケージのルートは「上から辿って最初に `__init__.py` か `__init__.pyi` があるディレクトリ」とする | `google/cloud/storage` のような名前空間パッケージと、`requests-stubs` のような型だけの配布物を拾える               |
| 直下の `.py`・`.pyi` も入口として扱う                                                               | six、typing-extensions に対応する                                                                                  |
| `py.typed` は推奨パスから外し、Metadata に `Typed: yes / partial / no` と書く                       | 読む中身が無いのに枠を使っている。空の `py.typed` も「型あり」で、`partial` と書かれたときだけ部分対応             |
| `*-stubs` は `py.typed` が無くても `yes` とする。複数のパッケージで違うときは、パッケージごとに書く | 型だけの配布物には `py.typed` が無いことがある                                                                     |
| `tests`・`test` という名前のディレクトリは、件数と合計バイト数の 1 行に畳む                         | numpy の索引の約半分を占める                                                                                       |
| ただし、それ自体がパッケージのルートとして選ばれたディレクトリは畳まない                            | `test` という名前のパッケージを隠さないため。直下かどうかで決めると、sdist（Step 6）の直下の `tests/` が畳まれない |
| `testing` は畳まない                                                                                | `numpy.testing` のように公開 API のことがある                                                                      |
| 50,000 バイト以上の `.py`・`.pyi` を、大きい順に最大 10 件 `Large files` に出す。畳んだテストは除く | 全部読まずに検索すべきファイルを先に知らせる。numpy は、除かないと上位 10 件の半分がテストになる                   |

- 圧縮は、2,000 件の打ち切りより**前**に行う。順番が逆だと、テストで枠を使い切る。
- `*-stubs` と `.pyi` だけの入口は import できない。`infer_modules` に渡す import 名からは除く。
- `.data` と `.dist-info` は、パッケージのルートの検出から除く。
- 推奨パスの上限 8 件と、METADATA の 1 枠を確保する動きは保つ。`_` 始まりを後回しにする規則は、名前空間の下にも当てる。
- `Import` は最後の節である必要がある（`upsert_import_section` が、そこからファイルの末尾までを置き換える）。新しい節はその前に置く。

## 実行中に判明した変更

- `tests`・`test` という名前のルートは、`_` 始まりと同じく、ほかにルートが無いときだけ選ぶ。常に選ぶと、`__init__.py` を持つ直下の `tests/` が畳まれないため。
- `infer_modules` の推定も同じ選び方になり、名前空間パッケージは `google.cloud.storage` のようなドット区切りの名前を返す（`top_level.txt` があるときは従来どおり）。
- 実測: numpy は File tree 節が 469 行、索引全体が 503 行。six・typing-extensions・google-cloud-storage・attrs は、すべて実装の入口が推奨パスに出た。

## ルール更新ポイント

- `tools/pyinspect/README.md` の「出力契約」: 必須の節、推奨パスの決め方、畳む条件。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 1 項目。
- **完了条件**: six・typing-extensions・google-cloud-storage・attrs で実装の入口が推奨パスに出る。numpy の File tree 節が 550 行以下になる（着手前は索引全体で 969 行）。
