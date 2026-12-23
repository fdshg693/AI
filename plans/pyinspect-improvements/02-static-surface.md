---
type: Plan Step
status: implementing-done
---

# Step 2: 公開名とシグネチャを静的解析で索引に載せる

## やること

パッケージの入口を `ast` で解析し、公開名・種類・定義の場所・シグネチャを、索引の `Public surface` 節に常に載せる。パッケージのコードは実行しない。

## 読むべきファイル・実行推奨Grep

- 優先度 高: Step 1 で作る `layout.py`、[`inspect.py`](../../tools/pyinspect/pyinspect_core/inspect.py) の `_write_index_file`（キャッシュヒット時も通る）
- 優先度 高: 実物の `__init__.py`。requests（再 export）、pydantic（遅延 import と `TYPE_CHECKING`）、numpy（条件分岐の中の定義）、attrs（入口が 2 つ）
- 優先度 中: [`wheel_fixtures.py`](../../tools/pyinspect/tests/wheel_fixtures.py) の `build_wheel_bytes`（`extra_files` でケースを作れる）

## 触るファイル

### 新規

- `tools/pyinspect/pyinspect_core/surface.py` — 1 ファイルの解析、再 export の追跡、表示用の行の生成
- `tools/pyinspect/tests/test_surface.py`

### 変更

- `pyinspect_core/index.py`・`inspect.py` — `Public surface` 節を足す
- `pyinspect_core/config.py` — 件数・行の長さ・追跡の深さの上限
- `tests/test_index.py`、`README.md`（出力契約、ファイル構成）

## 決定事項・注意点／落とし穴

| 決定                                                                                                        | 理由                                                                               |
| ----------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `__all__` が静的に決まればそれを公開名とする。無ければ `_` で始まらない定義と再 export を並べる             | `--import` の規則（`__all__` を優先）に合わせる                                    |
| `__all__` は、リストかタプル、それらの連結、`+=`、`append`・`extend` まで読む。それ以外は「一部だけ」と書く | 値を計算し始めると際限が無い                                                       |
| `if`・`try` の中も読む。`TYPE_CHECKING` の中も含める                                                        | numpy は条件分岐の中、pydantic は `TYPE_CHECKING` の中に名前がある                 |
| 再 export は同じ配布物の中だけ追い、深さの上限と循環の検出を入れる。外部のものは import 元の名前だけを書く  | 依存は展開していない                                                               |
| `import *` は、参照先の `__all__` か公開名で展開する                                                        | bs4 や attrs の周辺でよく使われる                                                  |
| `__all__` が無い入口では、外部ライブラリや標準ライブラリの import を公開名に含めない                        | `import sys` などが混ざるのを防ぐ。`--import` の結果とは差が出るので README に書く |
| ただし `from X import Y as Y` の形は、外部のものでも公開名に含め、import 元を書く                           | 明示的な再 export の書き方。`fastapi.status` がこの形                              |
| 実装の `.py` を優先し、無いときか定義が見つからないときに隣の `.pyi` を見る                                 | コンパイル済みのモジュールには `.py` が無い                                        |
| 1 つの入口につき最大 200 件、1 行は 160 文字まで。超えたら件数を書く                                        | pydantic（153 件）は全部入り、索引が膨らみすぎない                                 |
| 打ち切りは表示のときだけ行い、解析の結果は全件持つ                                                          | `--symbol` と `--diff` が、打ち切った結果から誤った答えを出さないため              |

- ソースは**バイト列のまま** `ast.parse` に渡す。文字コードの宣言を `ast` に任せられる。
- 構文エラー、深すぎる入れ子（`RecursionError`・`MemoryError`）、NUL を含むファイルは飛ばし、「解析できなかった」と索引に書く。解析の失敗で CLI 全体を失敗させない。
- 解析には、pyinspect を動かしている Python の文法が使われる。新しい構文だけを使うパッケージは解析できないことがある。
- 解析中の `SyntaxWarning` は stderr に出さない。
- 同じ名前が条件分岐で何度も定義されるとき（`overload` を含む）は、最初の場所と件数を書く。
- 相対 import は、`__init__.py` と通常のモジュールで起点が違う。両方をテストする。
- シグネチャの既定値は `ast.unparse` の結果をそのまま使い、長ければ切る。

## 実行中に判明した変更

- 1 行に収まらない関数は、型注釈を省いて `(annotations omitted)` と書く。fastapi の `Annotated[..., Doc(...)]` は長く、そのまま切ると引数名が 1 つ目しか残らないため。`Definition.signature()` は省かない全文を返すので、Step 4・7 の比較にはこちらを使う。
- `.pyi` では、同じ配布物からの import も `Y as Y` の形だけを公開名にする（PEP 484）。
- 「一部だけ」のときは、読めた `__all__` の名前に、定義と再 export を足して並べる。名前が余分なこともあると README に書いた。モジュールに `__getattr__` があり `__all__` が無いときも「一部だけ」にする。
- 表示するルートは最大 8 件とした。名前の上限だけでは、ルートの多い配布物で索引が膨らむため。
- 索引の `## Import` の検出を、見出し行全体の一致に変えた。`### Importer` のような見出しを誤って切り取らないため。
- 実測: 6 件の公開名は requests 25、bs4 22、fastapi 20（`status` を含む）、pydantic 153、attrs 38（同梱の `attr` は 34）、numpy 485（「一部だけ」）。解析は最も遅い numpy で約 0.7 秒。

## ルール更新ポイント

- `tools/pyinspect/README.md`: `Public surface` 節の意味、実際に import した結果との差、「一部だけ」の意味。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「1 ファイルの解析」「再 export の追跡」「索引への組み込み」の 3 つ。コミットは 1 つでよい。
- **完了条件**: requests・bs4・fastapi・pydantic・attrs で、公開名と定義の場所が索引に出る。fastapi では `status` も出る。numpy は「一部だけ」と出るか、全部取れる。解析で増える時間が、試すパッケージすべてで 1 秒未満。
