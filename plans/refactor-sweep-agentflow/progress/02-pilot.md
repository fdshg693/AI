# Step 2: パイロット（Claude と Codex で同じチャンク）

## 基準値（開始前の `just analyze`、2026-12-18T14:50）

| カテゴリ         | 件数 |
| ---------------- | ---: |
| complexity       |  943 |
| intentional-copy |  244 |
| unused           |  133 |
| duplication      |  100 |
| bug-risk         |   89 |
| simplification   |   83 |
| performance      |   55 |
| dependency       |   13 |
| lint             |    2 |

ruff の内訳は complexity 571・bug-risk 89・simplification 83・performance 55・unused 6・lint 2（計 806）。

## チャンク

`workflow/automation/` の ruff の機械的な指摘 16 件のうち 8 件（SIM105 1・B904 1・B905 3・PERF401 3、7 ファイル）。目標文は `temp/refactor-sweep/s2-pilot.md`（gitignore）。

外した 8 件:

- B008 6 件（`typer.Option` / `typer.Argument` を引数の既定値に書く typer の定型）。書き換えると CLI の書き方そのものが変わる。誤検知として扱い、解析の ruff 設定（`ruff-analysis.toml`）の `flake8-bugbear.extend-immutable-calls` で消すかを Step 3 で決める
- SIM115 2 件（`launchd.py` / `systemd.py` の `NamedTemporaryFile(delete=False)`）。`with stream:` で閉じており、`with` に入れ替えると write の失敗時に一時ファイルを消す `finally` との順序が変わる。誤検知として扱う

## 2 実行の比較

同じ目標文・同じ base（workflow 19b3110）・`--max-iterations 10`・`--verify-preset automation`・`--runner main`。2 本を約 50 秒ずらして同時に走らせた。

| 指標               | Claude（sonnet、[3965](../../../workflow/agentflow/dogfood/findings/20261218T055124Z-todo_runner-3965.md)） | Codex（terra、[2bb1](../../../workflow/agentflow/dogfood/findings/20261218T055212Z-todo_runner-2bb1.md)） |
| ------------------ | ----------------------------------------------------------------------------------------------------------: | --------------------------------------------------------------------------------------------------------: |
| 対象の解消         |                                                                                                       8 / 8 |                                                                                 8 / 8（worktree の ruff） |
| 余計な変更         |                                                                                                        なし |                                                                                                      なし |
| 検証               |                                                                                           7 反復すべて pass |                                                                                         7 反復すべて pass |
| 反復 / タスク      |                                                                           7 / 7（毎反復 +1、stop all_done） |                                                                         7 / 7（毎反復 +1、stop all_done） |
| トークン（合計）   |                                                                                                     252,848 |                                                                                                   876,381 |
| トークン（1 反復） |                                                                                                    31k〜46k |                                                                                                 95k〜162k |
| 費用               |                                                                               $0.3435（1 反復 $0.04〜0.06） |                                                                                                  取れない |
| ターン / item      |                                                                                           46 ターン（6〜8） |                                                                           68 item（9〜11）、ツール失敗 11 |
| 所要時間           |                                                                                                  2 分 35 秒 |                                                                                                9 分 22 秒 |
| 取り込み時の手直し |                                                                                                        なし |                                                       （捨てた。`schtasks.py` の中間変数 1 か所だけ違う） |

取り込んだのは Claude 側（workflow 6143203）。`just analyze --only ruff` で ruff 806 → 798、workflow/automation の bug-risk・simplification・performance・lint は B008 6・SIM115 2（除外したもの）だけになった。

Codex のツール失敗 11 回はすべて NEXT.md への `apply_patch`（findings 2bb1、backlog に追加）。シェルは読み取りだけに使った。

## 後続 STEP に反映したこと

- 目標文のテンプレートと 1 実行の上限を [02-pilot-ab.md](../02-pilot-ab.md) の「決めたテンプレートと上限」に書き、Step 3〜7 はそこを参照する
- B008（typer）・SIM115（`NamedTemporaryFile(delete=False)`）の扱いを [03-ruff-mechanical.md](../03-ruff-mechanical.md) の決定事項に足した
