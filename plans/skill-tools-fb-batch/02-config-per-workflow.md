---
type: Plan Step
status: implementing-done
---

# Step 2: 起動するワークフローの設定だけを必須にする + cline の例のモデル ID 差し替え

## やること

- `load_config` が `WORKFLOW_SPECS` の 3 ワークフロー全部のテーブルを必須にしているのを、**書かれているテーブルだけ検証し、無いテーブルは許す**形に変える。
- 起動するワークフローのテーブルが無いときのエラーは、`load_config_or_exit(path, workflow=WORKFLOW)` に引数を足して 1 か所で出す。3 ワークフローの main はどれも、`load_config_or_exit` の直後（`add_loop_args` などパーサを組む前）にこれを通るので、`--help` を含めて「設定を読めません: <path>: [workflows.<name>] がありません」で終了する。他のワークフローの欠落では失敗しない。
- `Config.resolve_component()` / `allowed_catalog()` は `self.workflows[...]` を直接引いているので、`Config.workflow()` 経由にそろえ、未定義なら KeyError ではなく `ValueError` にする（起動時検査をすり抜けた呼び出しへの保険）。
- `config.example.toml:66` の `[models.cline-pass]` の例の `cline-pass/minimax-m3` を、FB で動作を確認済みの ID（`cline-pass/minimax-m3.1-flash`）に差し替える。AGENTS.md に ID の記述は無い（エイリアス `minimax` だけ）が、同じ箇所の「単体テストのみで、実 API は未確認」の記述（63 行目付近）は FB での確認（2026-12-16、@cline/agents 0.2.0）を反映して直す。テスト内の ID は架空の値でよいので変えない。

## 読むべきファイル・実行推奨Grep

**検証の流れを確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/common/config.py` — `load_config` の `[workflows.<name>]` の節（`raw_workflows` → `result`）、`Config.workflow()` / `resolve_component()` / `allowed_catalog()`
- 読む: `workflow/agentflow/src/agentflow/common/validate.py` — `Checker.table` が `None` を「テーブルが必要です」にする箇所
- Grep: `\.workflow(\|resolve_component(\|allowed_catalog(` — 各ワークフロー・CLI で config からワークフローを引く箇所（エラーの出し場所を 1 か所に寄せる）

**影響範囲を確認するため（優先度: 中）**

- 読む: `workflow/agentflow/src/agentflow/common/test_config.py` — 3 テーブルが揃う前提のテスト
- 読む: `workflow/agentflow/src/agentflow/workflows/conftest.py` — テスト用 config の作り方
- 読む: `workflow/agentflow/config.example.toml` の冒頭と `[workflows.*]` のコメント — 「3 ワークフローとも必須」を前提にした記述が無いか

## 触るファイル

### 変更

- `workflow/agentflow/src/agentflow/common/config.py` — 無いワークフローのテーブルを許す。`Config.workflow()` で未定義なら `ValueError`（設定のパス付き）
- `workflow/agentflow/src/agentflow/common/test_config.py` — 1 ワークフローだけの設定が読める・未定義のワークフローを引くとエラー・書かれたテーブルは従来どおり厳密に検証、のテスト
- `workflow/agentflow/src/agentflow/common/cli.py` — `load_config_or_exit` に `workflow` 引数。Step4 の extra 検査も同じ関数に足す
- `workflow/agentflow/src/agentflow/workflows/minimal_agent/`・`todo_runner/`・`todo_detail_runner/` の main — `load_config_or_exit(..., workflow=WORKFLOW)` を渡す
- `workflow/agentflow/src/agentflow/test_cli.py` — 必要ならテスト用設定の調整
- `workflow/agentflow/config.example.toml` — cline の例の ID、ワークフローのテーブルが「使うものだけでよい」旨のコメント
- `workflow/agentflow/AGENTS.md` — 実 API 確認の例の ID、設定の必須範囲

## 決定事項・注意点／落とし穴

| 決定                                                                                           | 理由                                                                                                                    |
| ---------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| 無いテーブルは許し、書かれたテーブルは従来どおり全キーを検証する                               | コアごとに小さい設定を分けて持ちたいという FB の用途に合い、タイプミスの検出力は落とさない                              |
| エラーは起動するワークフローを引いた時点で出す（`load_config` に起動ワークフロー名を渡さない） | `load_config` の呼び出し元（`bench_startup.py`・テスト）を変えずに済む。`agentflow list` は設定を読まないので影響しない |
| `[workflows]` テーブル自体が無い設定も、全ワークフロー未定義として読み込みは通す               | どのワークフローも使えない設定は起動時にエラーになるので、読み込みで止める必要はない                                    |

- 注意: `load_config(workflows=...)` は「未知のテーブルを弾く集合」としての意味を保つ（テストで確認する）。
- 注意: `todo_detail_runner` の planner は `allowed_catalog` で他ワークフローを参照しないか確認する（参照していれば未定義時の扱いを決める）。
- 注意: minimal_agent は main で `config.workflow()` を呼ばず、未定義だと `run()` の `except ValueError` で「モデルを決められません」になる。起動時検査を main に置くのはこれを避けるため。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` の設定の節: 「`[workflows.<name>]` は起動するものだけ書けばよい。無いワークフローを起動するとエラー」を 1 行追記。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「設定の必須範囲の変更 + テスト」「cline の例の ID 差し替え」の 2 コミット。

## 実行結果

- `workflow/` の `f38da31`（設定の必須範囲。agentflow 0.2.6）と `3039d50`（cline の例の ID）。`uv run pytest workflow/agentflow` は 488 passed / 4 skipped。
- 計画との差分なし。`todo_detail_runner` の planner は `allowed_catalog(WORKFLOW)` だけを引き、他ワークフローを参照しないことを確認した。
