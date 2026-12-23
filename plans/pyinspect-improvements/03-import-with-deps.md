---
type: Plan Step
status: implementing-done
---

# Step 3: `--import` を依存込みの明示オプションにする

## やること

`--import` で依存も隔離 venv に入れ、依存のあるパッケージでも import が成功するようにする。あわせて、別の `--module` を指定しても前の結果が返る不具合を直す。

## 読むべきファイル・実行推奨Grep

- 優先度 高: [`importer.py`](../../tools/pyinspect/pyinspect_core/importer.py) の `run_isolated_import`、[`inspect.py`](../../tools/pyinspect/pyinspect_core/inspect.py) の `retry_import` の周辺
- 優先度 中: [`cache.py`](../../tools/pyinspect/pyinspect_core/cache.py) の `CacheState`
- 優先度 中: [`dependency-policy.md`](../../maintenance/docs/dependency-policy.md) — 公開から 7 日待つ方針

## 触るファイル

### 新規

- `tools/pyinspect/tests/test_importer.py` — `subprocess.run` を置き換え、渡す引数と失敗時の理由を確かめる

### 変更

- `pyinspect_core/importer.py` — 依存の導入、エラーの要約
- `pyinspect_core/cache.py`・`inspect.py` — import したモジュール名を状態に残し、違うときはやり直す
- `pyinspect_core/config.py` — 導入と import のタイムアウトを分ける
- `pyinspect_cli.py`（`--help`）、`tests/test_inspect.py`、`README.md`

## 決定事項・注意点／落とし穴

| 決定                                                                          | 理由                                                                                                                                             |
| ----------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `--import` は常に依存も入れる。依存なしの動きは残さない                       | 依存なしで分かることは Step 2 の静的解析で足りる                                                                                                 |
| 依存は wheel だけを許す（`--only-binary :all:`）                              | sdist のビルドでは、任意のコードが導入時に動く                                                                                                   |
| 公開から 7 日未満の依存は入れない。日時を計算して `--exclude-newer` に渡す    | リポジトリの方針に合わせる。相対指定（`7 days`）は古い uv が読めない                                                                             |
| uv には `--no-config` を付ける                                                | 実行した場所の `pyproject.toml` の設定で結果が変わるのを防ぐ                                                                                     |
| `uv venv` の `--python` に、pyinspect 自身の Python（`sys.executable`）を渡す | wheel は自身の Python のタグで選ぶ。`--no-config` は `.python-version` も無視するので、渡さないと別の版の venv ができ、バイナリ wheel が入らない |
| 失敗の理由は、トレースバックの最後の例外の行だけを索引に書く                  | 今は全体が入り、読む価値があるのは最後の 1 行だけ                                                                                                |

- **安全性が変わる。** これまで import で動くのは対象のパッケージだけだったが、依存のコードも動く。隔離されるのは Python の環境だけで、OS の権限は同じ。`--help` と README に書く。
- `PYINSPECT_MAX_BYTES` は依存には効かない。README に書く。
- 7 日の制限のため、同時に公開される組（boto3 と botocore など）の最新版は失敗しうる。終了コード 5 で理由を出し、静的解析の結果を使ってもらう。
- 古いキャッシュの状態にはモジュール名が無い。無いときは「違う」とみなしてやり直す。
- 推定したモジュール名と `--module` で渡した名前が同じなら、やり直さない。

## 実行中に判明した変更

- uv の失敗は最後の 1 行だけでは原因が分からないので、進捗の行を除いたメッセージ全体を 1 行にまとめ、500 文字で切る。import の失敗は計画どおり例外の行だけ。
- 子プロセスの出力は UTF-8 で読む。uv は常に UTF-8 で書くため、Windows の既定の文字コードでは依存解決のエラーを読めない。
- import は一時フォルダを作業場所にし、`python -I` で動かす。実行した場所や `PYTHONPATH` にある同名のモジュールを読まないため。
- モジュール名を推定できないパッケージで `--module` を省くと、前に成功した結果があっても終了コード 5 にする。結果が実行の順番で変わらないようにするため。
- 実測（2026-12-23）: requests・bs4・fastapi・numpy は終了コード 0（3〜7 秒）。attrs は `attr` と `attrs` で結果が切り替わる。boto3 の最新版は、botocore が公開 7 日未満のため終了コード 5。

## ルール更新ポイント

- `tools/pyinspect/README.md`: 「取得の方針」の 6、`--import` の説明、終了コード 5 の意味。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「依存の導入」「モジュール名の不具合」の 2 つ。
- **完了条件**: requests・`beautifulsoup4 --module bs4`・fastapi と、バイナリ wheel の numpy で、`--import` が終了コード 0 になる。attrs で `--module attr` の次に `--module attrs` を指定すると、結果が切り替わる。
