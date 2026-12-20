# Step 1 調査: 詳細結果

> [../01-research-windows-and-known-failures.md](../01-research-windows-and-known-failures.md) の実行記録。後続への作業指示は各ステップのプラン本文が正本。

## 環境（2026-12-20）

Windows 11 Pro 10.0.26300、git 2.47.1.windows.1（`core.autocrlf=true`、`core.longpaths` 未設定）、lefthook 2.1.9、just 1.48.1、uv 0.11.32、pnpm 11.15.0、Python 3.13.9（既定エンコーディング cp932）。clone 元はアンブレラ `7fd7747`。

## ハーネス

`uv run --frozen python -X utf8 -u plans/precommit-followups/rough/real-hooks.py C:/Users/<user>/AppData/Local/Temp/rh` で 23 ケースを 1 回ずつ流し、`all ok`（NG 0 件）。NOTES は次の 2 件で、どちらも既知。

- `normal: umbrella uv.lock rewritten` → 02 で直す
- `not_checked_out: local-configs-check fails while a submodule is deinitialized` → 04 で直す

`submodule_skill_commit` は、1 回目のコミットが未ステージの `CATALOG.md` で止まることを期待値にしている（03 で直す）。

### 流すまでに踏んだハーネス側の問題

フックの不具合ではない。

| 症状                                                           | 原因                                                                                | 対処                                                                                    |
| -------------------------------------------------------------- | ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------- |
| `submodule update` が `Filename too long`                      | 78 文字の作業場所の下で `agent-compat` の fixture が Windows のパス長の上限を超えた | 短い作業場所にした                                                                      |
| `chore: overlay` のコミットが `nothing to commit`              | 上書きする未コミットの変更が無いと空のコミットになる（OS は無関係）                 | `--allow-empty` を足した                                                                |
| `UnicodeDecodeError('cp932')`                                  | `read_text()` などに `encoding` の指定が無い                                        | `python -X utf8` で起動した。環境変数ではないので、フックの子プロセスには引き継がれない |
| 2 回目の `--setup` の `shutil.rmtree` が `PermissionError(13)` | git のオブジェクトが読み取り専用                                                    | 作業場所を手で消した。`onexc` で書き込み可にしてやり直す形なら消せることを確認した      |

## 調査観点ごとの結果

| 観点                                          | 結果                                                                                                                                                                                                                                                              |
| --------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `resolve_origin()` が `C:\...` を受け付けるか | 問題なし。アンブレラ・サブモジュールの両方のコミットが通った                                                                                                                                                                                                      |
| `--origin` のクオート                         | 問題なし。同じ `windows-shell` の justfile で引数を表示させ、空白入りのパスとドライブ直下（`C:\`）が正しく渡ることを確認。空白を含み末尾が `\` のパスを直接渡すと `C:\a b"` に崩れるが、`invocation_directory_native()` が末尾に `\` を付けたのはドライブ直下だけ |
| 一時 index（`next-index-*.lock`）の判定       | 問題なし。`commit_paths` が `path-limited commit` で止まり、index も作業ツリーも変わらない                                                                                                                                                                        |
| `_env_for()` のパス比較                       | 問題なし。`commit_all`・`commit_include` で版上げが同じコミットに入る                                                                                                                                                                                             |
| ロック中のファイルの書き換え                  | `PermissionError` は出なかった。ほかのプロセスがファイルを開いている状態は意図的には作っていないので、その場合は未確認                                                                                                                                            |
| 並列の fix ジョブの `index.lock` 競合         | 出なかった。各ケース 1 回の実行なので、低い頻度の競合は否定できない                                                                                                                                                                                               |

## `aim`・`icw`

`uv run --frozen pytest maintenance/scripts/tests/test_registered_cli_versions.py -vv` は 24 件すべて通過（38 秒）。macOS は手元に無く未確認。
