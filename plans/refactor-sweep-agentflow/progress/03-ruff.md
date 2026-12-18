# Step 3: ruff の機械的な指摘

## 前後の件数（`just analyze`、2026-12-18）

| カテゴリ（ruff） |  開始時 | 完了時 | 残り                                                                 |
| ---------------- | ------: | -----: | -------------------------------------------------------------------- |
| bug-risk         |      85 |      7 | B023 7（`tools/skill-tools` の `workflows/__init__.py`）             |
| simplification   |      82 |      6 | SIM115 6（ロックファイル 4・`workflow/automation` の一時ファイル 2） |
| performance      |      52 |      0 |                                                                      |
| lint             |       2 |      0 |                                                                      |
| **合計**         | **221** | **13** | 残りはすべて意図して残した（03-ruff-mechanical.md の決定事項）       |

208 件の内訳: agentflow の 8 実行で 193、手で直した `infra`・`templates` で 6、B008 9 は `ruff-analysis.toml` の `extend-immutable-calls` で消した。ruff の complexity も 571 → 561 になった（SIM102・PERF401 などの副産物）。

## 8 実行の比較

どれも `stop_reason: all_done`、毎反復 1 タスク完了、対象の解消 100%、表に無い変更なし。

| 実行（findings）                                                                                       | モデル | 件数 | ファイル | 反復 |  トークン |    費用 |  所要 | 検証の fail | 手直し                     |
| ------------------------------------------------------------------------------------------------------ | ------ | ---: | -------: | ---: | --------: | ------: | ----: | ----------: | -------------------------- |
| [ruff-workflow](../../../workflow/agentflow/dogfood/findings/20261218T061005Z-todo_runner-6f57.md)     | sonnet |    7 |        6 |    6 |   275,687 | $0.3437 |  3:17 |           0 | なし                       |
| [ruff-mcps](../../../workflow/agentflow/dogfood/findings/20261218T061325Z-todo_runner-22e7.md)         | sonnet |   23 |       11 |    6 |   293,882 | $0.4356 |  3:19 |           0 | なし                       |
| [ruff-tools-a](../../../workflow/agentflow/dogfood/findings/20261218T061649Z-todo_runner-a41e.md)      | sonnet |   21 |       17 |    6 |   345,633 | $0.4999 |  6:58 |           0 | なし                       |
| [ruff-skills-a](../../../workflow/agentflow/dogfood/findings/20261218T062904Z-todo_runner-8c4b.md)     | sonnet |   20 |       17 |    6 |   400,602 | $0.5159 |  1:39 |           0 | 3 か所（SIM114 → SIM108）  |
| **sonnet 合計**                                                                                        |        |   71 |       51 |   24 | 1,315,804 | $1.7951 | 15:13 |           0 |                            |
| [ruff-maintenance](../../../workflow/agentflow/dogfood/findings/20261218T061030Z-todo_runner-b952.md)  | terra  |   21 |       12 |   10 | 2,309,975 |       — | 13:13 |           0 | 1 か所（SIM102 → PERF401） |
| [ruff-agent-compat](../../../workflow/agentflow/dogfood/findings/20261218T062347Z-todo_runner-86e5.md) | terra  |   27 |       18 |    9 | 1,595,351 |       — | 11:31 |           0 | 生成物の作り直し           |
| [ruff-tools-b](../../../workflow/agentflow/dogfood/findings/20261218T063045Z-todo_runner-6443.md)      | terra  |   40 |       24 |   10 | 1,751,843 |       — |  9:54 |           0 | なし                       |
| [ruff-skills-b](../../../workflow/agentflow/dogfood/findings/20261218T063519Z-todo_runner-64e2.md)     | terra  |   34 |       22 |    9 | 1,351,469 |       — |  7:09 |           4 | なし                       |
| **terra 合計**                                                                                         |        |  122 |       76 |   38 | 7,008,638 |       — | 41:47 |           4 |                            |

読み方の注意:

- 手直しはどれも目標文か環境が原因で、モデルの誤りではない。検証の fail 4 回も、後のタスクで直す E741 が標準の ruff 設定で出たため。**この STEP の精度では、2 つのモデルに差は出なかった**。
- 1 反復あたりのトークンは sonnet 約 55k、terra 約 184k。ただし terra の約 9 割はキャッシュの読み取り（`cached_input_tokens`。maintenance の反復 1 で 168,904 / 187,246）。
- 所要時間には反復ごとの検証（pytest）が入る。検証の長さは実行によって 2〜40 秒台と違い、2 本を同時に走らせたので、モデルの速さの比較には使えない。
- terra は NEXT.md への `apply_patch` に 38 反復で 47 回失敗した（maintenance 16・agent-compat 14・tools-b 10・skills-b 7）。成果物への影響は無い（backlog 済み）。
- 1 ファイルあたりの費用（sonnet）は、1 ファイル = 1 タスクの workflow で $0.057、2〜3 ファイル = 1 タスクの残りで $0.029〜0.040。

## 検証

- 取り込み後の全体で、開始時と同じ 19 パッケージの pytest がすべて pass（件数も同じ）。agentflow は `src/` だけを集めた（`logs/codex_home` のテストを拾わないため）。
- worktree では動かせないテストはメインで流した: `maintenance/scripts` の `test_registered_cli_versions.py`、`issue-to-pr` の `test_repo_root_is_the_workflow_checkout`、`doc-transcription`（隔離環境で 37 passed）。
- テストの無いもの（`playwright-app`・`ai-usage`・`my-agents`・多くのスキルのスクリプト）は、ruff と差分のレビューだけ。`ai-usage` と `my-agents` は import も確かめた。
- フックの生成物はメインで作り直し、`generate-check` を通し、`just hooks-update`・`just sub-agent-hooks-update` を流した。

## 途中で直した道具

- `dogfood.py` の `start`: アンブレラの worktree を作るとき、post-checkout フックが空のサブモジュールで失敗して止まった。`git worktree add` だけ `LEFTHOOK=0` にした（workflow a7e9cec）。
