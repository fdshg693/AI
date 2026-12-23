---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-index-display.md](01-index-display.md) — 推奨パスの修正と、ファイルツリーの圧縮
- [x] [02-static-surface.md](02-static-surface.md) — 公開名とシグネチャを静的解析で索引に載せる
- [x] [03-import-with-deps.md](03-import-with-deps.md) — `--import` を依存込みの明示オプションにする
- [x] [04-symbol-lookup.md](04-symbol-lookup.md) — `--symbol` で定義の場所を引く
- [x] [05-cache-without-network.md](05-cache-without-network.md) — 版ピンのキャッシュヒットで通信しない
- [x] [06-sdist.md](06-sdist.md) — wheel が無い版は sdist を展開する
- [x] [07-version-diff.md](07-version-diff.md) — `--diff` で 2 つの版を比べる
- [x] [08-skill-and-verification.md](08-skill-and-verification.md) — スキルの同期と実パッケージでの確認
- [ ] [09-bug-fixes.md](09-bug-fixes.md) — 見つかった不具合をまとめて直す

# pyinspect の調査効率の改善 - 概要

## 要件

- 索引を読んだあと、目的のシンボルに着くまでに読む量を減らす。
- 依存のあるパッケージでも、コードを実行せずに公開名とシグネチャが分かる。
- 版をピンしたキャッシュ済みのパッケージは、オフラインでも調べられる。
- wheel の無い版と、版どうしの違いも調べられる。
- 「解釈・要約はしない」「既定ではパッケージのコードを実行しない」は変えない。

### 現状の実測（2026-12-23、Windows、Python 3.13）

| 観点           | 結果                                                                                                  |
| -------------- | ----------------------------------------------------------------------------------------------------- |
| `--import`     | 試した 4 件がすべて失敗。requests・bs4・fastapi は依存不足、attrs は `--module` が必要                |
| 静的解析       | 6 件の `__init__.py` をそれぞれ 30ms 以下で解析。requests・bs4・pydantic・attrs は `__all__` が取れた |
| 推奨パス       | six・typing-extensions は METADATA だけ。google-cloud-storage は `py.typed` 3 件と METADATA だけ      |
| 索引の大きさ   | numpy は 969 行・55KB。うち 493 行が `/tests/`                                                        |
| 大きいファイル | fastapi の `routing.py` 280KB、bs4 の `element.py` 126KB                                              |
| 時間           | 起動だけで約 0.8 秒。requests の 2 回目（キャッシュあり）は約 1.0 秒                                  |

## 実装ステップ

1. [01-index-display.md](01-index-display.md)
2. [02-static-surface.md](02-static-surface.md) — Step 1 のパッケージ検出を使う
3. [03-import-with-deps.md](03-import-with-deps.md)
4. [04-symbol-lookup.md](04-symbol-lookup.md) — Step 2 の解析を使う
5. [05-cache-without-network.md](05-cache-without-network.md) — Step 3 のキャッシュ状態の変更が前提
6. [06-sdist.md](06-sdist.md) — Step 1 のパッケージ検出と Step 5 のキャッシュ経路が前提
7. [07-version-diff.md](07-version-diff.md) — Step 2・5・6 が前提
8. [08-skill-and-verification.md](08-skill-and-verification.md)
9. [09-bug-fixes.md](09-bug-fixes.md) — 実行中に足したステップ。Step 8 までに見つかった不具合を対象にする

番号順に進める。Step 4 までで主な効果が出るので、そこで区切ってもよい。

## 主要な決定事項

| 決定                                                                                 | 理由                                                                                   |
| ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------- |
| サブコマンドを足さず、`--symbol`・`--diff`・`--refresh` のフラグにする               | 第 1 引数は PyPI 名なので、`diff` などの名前のパッケージと区別できなくなる             |
| 既定と `--diff` の stdout は、これまでどおりパス 1 行。`--symbol` だけは一致行を出す | 場所を引くだけのときに、ファイルをもう 1 つ読ませないため                              |
| 静的解析は標準ライブラリの `ast` だけで行う                                          | 依存を増やさない。索引に要るのは名前・場所・シグネチャだけ                             |
| 静的に決められなかったことは、索引に「一部だけ」と書く                               | 欠けた一覧を完全なものと誤解させないため                                               |
| 終了コードは `6`（`--symbol` の一致なし）だけ足し、0〜5 の意味は保つ                 | 既存の呼び出し側を壊さないため                                                         |
| 索引の形式に版番号を付けない                                                         | キャッシュヒット時も `index.md` を作り直すので、古いキャッシュも自動で新しい形式になる |

## 変更/新規ファイル一覧

### 新規

- `tools/pyinspect/pyinspect_core/layout.py` — パッケージのルートとテストの検出（Step 1）
- `tools/pyinspect/pyinspect_core/surface.py` — 静的解析（Step 2・4）
- `tools/pyinspect/pyinspect_core/sdist.py` — sdist の展開（Step 6）
- `tools/pyinspect/pyinspect_core/diff.py` — 版の比較（Step 7）
- `tools/pyinspect/tests/` の `test_layout.py`・`test_surface.py`・`test_symbol.py`・`test_importer.py`・`test_cache.py`・`test_sdist.py`・`test_diff.py`

### 変更

- `tools/pyinspect/pyinspect_cli.py`、`pyinspect_core/` の `config.py`・`index.py`・`inspect.py`・`importer.py`・`cache.py`・`pypi.py`
- `tools/pyinspect/tests/` の既存テストと `wheel_fixtures.py`
- `tools/pyinspect/README.md`・`pyproject.toml`（`description`）
- `tools/_plugin/my-tools/skills/inspecting-python-libraries/` の `SKILL.md`・`README.md`

## ルール更新ポイント

- `tools/pyinspect/README.md`: CLI の契約の正本。各ステップで、変えた契約をその場で直す。
- `inspecting-python-libraries/SKILL.md`: 使い方の判断。Step 8 でまとめて直す（途中で直すと版バンプが何度も起きるため）。
- リポジトリ全体の規約に足すものは無い。

## 進め方

- **TODO化**: 1 ステップを 1 つの TODO・1 コミットにする。コミットは `tools` サブモジュールの中で行い、最後にアンブレラのポインタを更新する。
- **着手前**: `uv run plans/snapshot_plan.py plans/pyinspect-improvements` で初版を凍結する。
- **不具合**: 途中で見つけた既存の不具合は、そのステップでは直さず [09-bug-fixes.md](09-bug-fixes.md) の一覧に足す。そのステップの変更で入れた不具合と、直さないと進めないものは、その場で直す。
- **テスト**: `tools/pyinspect` で全件を実行する（着手前は 46 件、約 10 秒）。通信はすべて `FakeSession` で置き換える。
- **uv の版**: Git Bash の素の `uv` は 0.9.7 に解決されることがあり、`uv.lock` を読めない。`mise exec -- uv`（0.13.15 を確認済み）を使う。
