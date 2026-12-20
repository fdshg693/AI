---
type: Plan
status: ready
---

## 実装ステータス

- [ ] [01-token-total.md](01-token-total.md) — agy の合計トークンの数え方を、ほかのコアにそろえる
- [ ] [02-runs-show.md](02-runs-show.md) — `runs show` に、上限の単位での使用量・トークンの内訳・ツールの失敗を出す
- [ ] [03-limits-and-models.md](03-limits-and-models.md) — 設定例の上限と、実測したモデルの記録を直す
- [ ] [04-skill-and-close.md](04-skill-and-close.md) — `agentflow-cli` スキルを直し、FB を解決済みにする

# agentflow 宛ての FB 6 件の修正 実装プラン - 概要

`skill-tools feedback list` の open 6 件（2026-12-20）をすべて片付ける。6 件とも宛先は agentflow（本体 5 件、付属スキル `agentflow-cli` 1 件）で、skill-tools 自体への FB は無い。

## 要件

FB の本文は `tools/skill-tools/fb/` にある（gitignore されていて、この端末にだけある）。

| FB                                             | 内容                                                                                                                | 直すステップ |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- | ------------ |
| `tools/agentflow/20261220-115404-fb.md`        | agy の `total_tokens` がキャッシュの読み取りを含まず、コア間の比較と上限がずれる                                    | 01・02・03   |
| `tools/agentflow/20261220-125601-fb.md`        | 設定例の copilot_cli・cline の上限（15 回・20 万トークン）が小さすぎる                                              | 03           |
| `tools/agentflow/20261220-125608-fb.md`        | TURNS が agy では常に 1、codex では空欄で、上限までの余裕が読めない                                                 | 02           |
| `tools/agentflow/20261220-125614-fb.md`        | 成功した反復の `tool_errors` の件数が `runs show` に出ない                                                          | 02           |
| `tools/agentflow/20261220-125620-fb.md`        | 5 コア・9 設定の実測と、設定例・`registry/models.yaml` への提案                                                      | 03           |
| `skills/agentflow-cli/20261220-125623-fb.md`   | スキルに、claude 以外のコアの上限の見積もり・費用 0 の扱い・モデルの選び方・移動の後始末が足りない                  | 04           |

FB と重なる [backlog](../../workflow/agentflow/dogfood/backlog.md) の 2 件（TURNS と `max_turns` の単位、トークンをキャッシュの読み取りと分けて出す）も 02 で済む。

FB の数値は、残っている実行記録（別リポジトリの `.agentflow/logs/runs/`）の `result.json` と照合した。例の上限を超えた反復は copilot_cli が 13 中 11、cline が 12 中 10 で、FB のとおり。

## 実装ステップ

1. [01-token-total.md](01-token-total.md) — agy コアの `total_tokens` を「入力＋キャッシュの読み取り＋出力」にする。上限の判定も同じ値になる
2. [02-runs-show.md](02-runs-show.md) — 上限を `result.json` に残し、`runs show` の表と `--iteration` の表示を直す
3. [03-limits-and-models.md](03-limits-and-models.md) — `config.example.toml`・`model-comparison.md`・`registry/models.yaml`
4. [04-skill-and-close.md](04-skill-and-close.md) — スキルの本文、`feedback resolve`、サブモジュールのポインタ

順に進める。03 の agy の上限は 01 の数え方が前提で、04 は 02 の表示と 03 の文書を参照する。01 だけを先に公開すると、設定例のままの agy の上限で正常な反復が止まるので、01〜03 は同じ push にまとめる。

## 主要な決定事項

| 決定                                                                                               | 理由                                                                                                                                                                                         |
| -------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| agy の合計の定義を変え、表示も「新規の入力・キャッシュの読み取り・出力」に分ける（FB の案の両方）  | 表示を分けるだけでは `max_total_tokens` の意味がコアで違うまま残る。定義をそろえるだけでは、合計の大半がキャッシュの読み取りだと分からない                                                     |
| トークンの内訳は `runs.py` が表示するときに計算し、`usage` のキーは変えない                        | 過去の記録にもそのまま効く。`--json` を読む側も壊れない                                                                                                                                      |
| claude の使用回数には `max_turns` を並べない                                                       | `num_turns` は並列のツール呼び出しも数えるので、`max_turns = 15` でも 21 になる。「21/15」と出すと超過に見える                                                                               |
| ツールの失敗は列にせず、表の下の 1 行と `--iteration` に出す                                       | 表はすでに 10 列ある。「まとめて done」の警告と同じ位置なので気付ける                                                                                                                        |
| ClinePass の `cost_usd` は 0 のまま変えず、スキルで読み方を説明する                                | SDK は「未報告」と「単価 0」を区別しない。コアで null にすると、単価のあるプロバイダの扱いまで推測になる                                                                                     |
| `cline-pass/glm-5.3` は `roles: []` で `models.yaml` に載せ、既定のモデルにはしない                | 実測は良いが、役割の下限を満たすことを確かめられない（2026-12-20 の `openrouter-models compare --provider z-ai` の Pareto に出ない）。`deepseek-v4-flash` と同じ「実測による例外」の扱いにする |
| `gpt-6-luna` は `models.yaml` の `models` に足さない                                               | intelligence 24 で simple の下限 35 を下回り、codex の実測でも手直しが要った。用途を限った注記は `model-comparison.md` に書く                                                                 |

## 変更/新規ファイル一覧

`workflow/`（サブモジュール）:

- `agentflow/src/agentflow/cores/agy/core.py`・`test_agy_core.py`（01）
- `agentflow/src/agentflow/common/run_record.py`・`loop.py`・`test_run_record.py`・`test_loop.py`（02）
- `agentflow/src/agentflow/runs.py`・`test_runs.py`（02）
- `agentflow/config.example.toml`（01・03）・`agentflow/src/agentflow/common/test_config.py`（03。例の値を検査している）
- `agentflow/AGENTS.md`（01〜03）
- `agentflow/dogfood/backlog.md`（02）・`model-comparison.md`・`README.md`（03）
- `_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md`（04）

アンブレラ: `registry/models.yaml`・`maintenance/docs/model-selection.md`（03）、`workflow` のポインタ（04）。`agentflow` の版が上がって `uv.lock` が変われば、ポインタの更新と同じコミットに入れる。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: 合計トークンの定義、`result.json` の `limits`、`runs show` の新しい表示、各コアの節
- `workflow/agentflow/src/agentflow/common/interface.py` の `AgentResult` の docstring: `total_tokens` はキャッシュの読み取りを含める、という契約（新しいコアを足す人が読む）
- `workflow/agentflow/AGENTS.md` の「コアを足す手順」: `runs.py` のコアごとの表にも足すこと（02）
- `maintenance/docs/model-selection.md`: 「役割の外のモデル」に、特定のコアで実測済みの選択肢として載せる場合（`glm-5.3`）を 1 行足す（03）

## 進め方

- **実行主体**: メインのエージェント。4 ステップが同じファイル（`AGENTS.md`・`config.example.toml`）を触るので並行にしない。
- **TODO化**: 1 ステップを 1 コミット（02 は「記録」と「表示」の 2 コミット）。`workflow` の中でコミットし、`registry/` とポインタはアンブレラでコミットする。
- 実装中に変えないもの: ほかのコアで失敗の記録を増やすこと、`dogfood.py`、`issue-to-pr`（上限の設定は agentflow と別）。
