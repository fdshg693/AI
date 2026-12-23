---
type: Plan Step
status: implementing-done
---

# Step 6: wheel が無い版は sdist を展開する

## やること

wheel が 1 つも無い版では sdist をダウンロードし、展開だけして索引を作る。ビルドはしない。

## 読むべきファイル・実行推奨Grep

- 優先度 高: [`pypi.py`](../../tools/pyinspect/pyinspect_core/pypi.py) の `parse_release`・`download_wheel`、[`inspect.py`](../../tools/pyinspect/pyinspect_core/inspect.py) の `_decide`
- 優先度 高: [`test_inspect.py`](../../tools/pyinspect/tests/test_inspect.py) の `test_no_wheel_is_metadata_only`
- 優先度 中: Python の `tarfile` の公式文書の「Extraction filters」（`web-lookup` スキルで確認する）

## 触るファイル

### 新規

- `tools/pyinspect/pyinspect_core/sdist.py` — sdist の展開
- `tools/pyinspect/tests/test_sdist.py`

### 変更

- `pyinspect_core/pypi.py` — sdist の情報の読み取り
- `pyinspect_core/index.py` — `PKG-INFO` を推奨パスに出す
- `pyinspect_core/surface.py` — `src/` を外したモジュール名、`--symbol` の並び
- `pyinspect_core/layout.py` — `src/` 配置への対応
- `pyinspect_core/inspect.py`・`cache.py` — 選択と、配布物の種類の記録
- `pyinspect_core/config.py`、`tests/wheel_fixtures.py`・`test_inspect.py`、`README.md`、`pyproject.toml`（`description`）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                     | 理由                                                                          |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| sdist を使うのは、使える wheel が 1 つも無いときだけ。wheel がサイズ超過のときは使わない                                                                                                 | 実際に入るものと違う中身を、同じものとして見せないため                        |
| 取得できたら `State: fetched:sdist`、終了コードは 0                                                                                                                                      | 実体を読めるという意味は wheel と同じ。種類は Status で分かる                 |
| `.tar.gz` と `.zip` に対応する。ほかの形式は metadata-only のまま                                                                                                                        | PyPI の sdist はほぼこの 2 つ                                                 |
| `tarfile` は `data` フィルタで展開する。使えない Python（3.11.4 より前）では sdist を扱わず、理由を出す                                                                                  | フォルダの外への書き込みや、リンクの悪用を防ぐ                                |
| 展開できない sdist は、すべて metadata-only（終了コード 4）にする。State は、サイズ超過が `metadata-only:over-size`、それ以外が `metadata-only:sdist-unextractable` で、理由を索引に書く | 今の経路のままだと、展開中の例外で終了コード 1 になり、索引も残らない         |
| リンクのメンバーは展開せずに飛ばし、件数を Status に書く                                                                                                                                 | `data` フィルタにも回避の不具合が見つかっている。読む用途ではリンクは要らない |
| 展開後の合計が `PYINSPECT_MAX_BYTES` の 10 倍を超えるなら展開しない                                                                                                                      | 圧縮爆弾の対策。tar は展開しながら数える                                      |
| sdist だけのときの `--import` は終了コード 5 にする                                                                                                                                      | ビルドで `setup.py` などのコードが動く                                        |

- **pyspark は解決しない。** sdist が 456MB あり、上限超過になる。理由は「wheel 無し」から「sdist がサイズ超過」に変わる。
- sdist は `name-version/` で包まれている。外側の 1 段を外してから `tree/` に置く。
- `src/` があれば、その下をパッケージのルートとして探す。`docs`・`examples`・`tests` にある `__init__.py` は入口に選ばない。
- METADATA の代わりに `PKG-INFO` を推奨パスに出す。
- 直下の `setup.py` を、単一ファイルのモジュールと間違えない（`conftest.py`・`noxfile.py` なども同じ）。
- Windows では、長いパスや、大文字と小文字だけが違う名前で展開に失敗しうる。これも `sdist-unextractable` にする。途中まで展開したものは残さない。
- yanked の扱いは wheel と同じにする。
- `_reuse_tree` は、`State` に `CacheState.status`、`Reason` に `read_wheel` の名前とサイズを書く。sdist では `fetched:sdist` と sdist のファイル名になるようにする。飛ばしたリンクの件数も、キャッシュから返すときに消えないように `.complete` に残す。
- `--import` がサイズの上限を無視する不具合など、既存の不具合はここでは直さない（[Step 9](09-bug-fixes.md)）。
- あとから wheel が公開されたら、版を省略したときか `--refresh` で wheel に切り替わるようにする。
- metadata-only のキャッシュは毎回通信して作り直す（Step 5）。既存の「wheel 無し」のキャッシュは、次の実行で sdist に置き換わる。

## 実行中に判明した変更

- 展開は `index.py` ではなく、新しい `sdist.py` に置いた。パス・リンク・サイズの検査がまとまった量になったため。
- `src/` の対応は `surface.py` にも要った。モジュール名が `src.demo` のままだと、`from demo.core import x` の再 export を追えない。
- sdist かどうかは、`*.dist-info` が無く、`PKG-INFO`・`setup.py`・`pyproject.toml` のどれかがあることで見分ける。wheel に `src/` があっても、これまでどおり `src.demo` と扱う。
- リンクの件数は `Reason` に書き、`.complete` の `skipped_links` に残す。`CacheState.status` は `fetched`・`fetched:sdist`・`metadata-only` のどれか。実体の有無は `is_fetched` で判定する。
- 取得済みの wheel は、PyPI に sdist しか残っていなくても、sdist に置き換えない。
- `pypi.py` の `WheelFile`・`download_wheel` は、sdist にも使うので `DistFile`・`download_file` に改めた。
- `lib/` など `src/` 以外の置き場所は判別しない（README に書いた）。
- 実在のパッケージでは docopt 0.6.2・sgmllib3k 1.0.0（`.tar.gz`）と wget 3.2（`.zip`）で索引と公開名を確かめた。どれも直下の単一ファイルで、`src/` 配置は単体テストだけで確かめた。pyspark 4.3.0 は想定どおりサイズ超過で終了コード 4。

## ルール更新ポイント

- `tools/pyinspect/README.md`: 「取得の方針」の 2（今は「sdist には落とさない」）と 5、終了コード 4 の意味。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 1 項目。
- **完了条件**: 単体テストで、`src/` 配置、フォルダの外を指すパス、リンク、展開後のサイズ超過、展開の失敗（終了コード 4 で索引が残る）、直下の `tests/` が畳まれることを確かめる。wheel が無く上限内の実在のパッケージを 1 つ選び、索引と公開名が出ることを確かめる。
