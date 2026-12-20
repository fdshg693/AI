---
type: Plan Step
status: implementing-done
---

# Step 4: `runs.py` からコアごとの読み方を切り出す

## やること

`workflow/agentflow/src/agentflow/runs.py`（845 行）から、コアごとに違う記録の読み方を `core_views.py` に移す。コアを足すときに触るのは `core_views.py`、表示を変えるときに触るのは `runs.py`、と分かれるのが目的。

- 移すもの: 全文の開き方（`_transcript`・`TRANSCRIPT_CORES` とコアごとの関数・`UMBRELLA_ROOT`）、`TokenSplit`・`CoreView`・`CORE_VIEWS`・`DEFAULT_VIEW`・`_view`、`_used_cell`、`Tokens`・`_tokens`・`_run_tokens`、`_tool_failures`・`_failures_text`・`FAILED_TOOL_WIDTH`
- `_state_diffs`（複雑度 24）は `runs.py` に残し、写しの読み込みと、2 つの写しの差分の作成を関数に分ける
- 表示の関数はこれ以上分けない

## 読むべきファイル・実行推奨Grep

**移す範囲を確認するため（優先度: 高）**

- 読む: `src/agentflow/runs.py` の 193〜391 行と `_state_diffs`
- 読む: `src/agentflow/test_runs.py` — `runs._transcript`・`runs._tokens`・`runs.Tokens`・`runs.CORE_VIEWS`・`runs.UMBRELLA_ROOT` の使い方と、`state_diffs` の検査

**外からの使われ方を確認するため（優先度: 中）**

- 読む: `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` の `agentflow.runs` の起動
- Grep: `CORE_VIEWS|TRANSCRIPT_CORES|runs\.py`（対象: `workflow/`）

## 触るファイル

- 新規: `src/agentflow/core_views.py`
- 変更: `src/agentflow/runs.py`
- 変更: `src/agentflow/test_runs.py` — 参照先を直す。`_state_diffs` のテストを足す
- 変更: `workflow/agentflow/AGENTS.md` — 構成の一覧と、コア追加の手順の 4・5
- 変更: `workflow/agentflow/dogfood/backlog.md` — `_state_diffs` の分割の項目を、済んだ分だけ消す

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                 | 理由                                                                                                                                    |
| ------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------- |
| 置き場所は `common/` ではなく、`runs.py` の隣の `src/agentflow/core_views.py`                                                        | 使うのは `runs.py` だけ。`common/` は workflows と cores の両方が使う層。ラフプランの `common/core_views.py` から変えた                 |
| 別モジュールから使う関数は、先頭の `_` を外す（`transcript`・`used_cell`・`tokens`・`run_tokens`・`tool_failures`・`failures_text`） | モジュールの外に見せる名前になるため                                                                                                    |
| `runs.py` からは `core_views.tokens(...)` のようにモジュール経由で呼ぶ                                                               | `show_iteration` の `transcript` など、同じ名前のローカル変数がある                                                                     |
| `_cut` は `core_views.py` に移して公開し、`runs.py` が import する                                                                   | `_tool_failures` が、ツール名を切り詰めてから数える。切り詰めを表示側に移すと、長い名前の数え方が変わる。逆向きに import すると循環する |
| `runs.py` に再 export を残さない                                                                                                     | 参照しているのはテストだけ                                                                                                              |

注意:

- **`cores/` の実装は import しない。** SDK の無い環境でも記録を読めるようにするため。今の `CoreView` の docstring にある理由も一緒に移す。
- `python -m agentflow.runs` での起動を残す。`dogfood.py` と `workflow/.claude/skills/` の文書が使う。
- `UMBRELLA_ROOT` は `AGENTFLOW_ROOT` から数えているので、モジュールを移しても値は変わらない。`Path(__file__)` から数え直さない。
- `_state_diffs` は、後ろの写しのフォルダ自体が無い回だけ差分を飛ばす。フォルダはあってファイルだけ無いときは、削除の差分になる。この区別のテストを先に足す。

### 完了の確認

- `workflow/agentflow` で `uv run pytest -q src` が全部通る（着手前は 582 成功）。
- 手元の実行記録に対する `runs list`・`runs show <run_id>`・`runs show <run_id> --iteration N` の出力が、`--json` の有無とも前後で一致する。コアの違う記録が複数あれば、それぞれで見る。
- `just analyze` で `_state_diffs` の認知的複雑度が 15 以下。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: 構成の一覧に `core_views.py` を足す。コア追加の手順の 4（`TRANSCRIPT_CORES`）と 5（`CORE_VIEWS`）の参照先を直す。
- `runs.py` は直した後も 600 行台の見込み。500 行を超えていれば、`maintenance/docs/static-analysis.md` の「大きくてもそのままにするもの」に「役割は実行記録の表示 1 つ」として書く。

## 計画との差分

- 2026-12-21: 差分なし。`_state_diffs` のテストは `--json` の `state_diffs` を通して 4 件足した（変更・追加、フォルダの無い写し、ファイルだけ無い写し、`agent/` だけ無い回）。4 件とも分割前のコードで通る。
- 結果: 582 → 586 成功。`_state_diffs` は認知的複雑度の指摘（15 超）から消え、`runs.py` の関数は最大 14。`runs.py` は 845 → 650 行、`core_views.py` は 230 行。手元の全 33 実行・全反復（claude・codex・agy）の `list`・`show`・`show --iteration N` の出力 467 通りが、`--json` の有無とも前後で一致した。cline・copilot_cli・cursor・copilot の記録は手元に無く、テストだけで確かめた。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 2 コミット（`core_views.py` への移動と `AGENTS.md` の更新／`_state_diffs` のテストと分割）。`workflow` の中でコミットする。
