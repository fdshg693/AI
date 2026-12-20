---
type: Plan Step
status: implementing-done
---

# 02: runs show で、上限までの余裕とツールの失敗を読めるようにする

## やること

1. 反復ごとに、実際に使ったコアの上限を `result.json` の `limits` に残す（今の `meta.json` の `limits` には反復回数と停滞の上限しか無い）。
2. 表の TURNS 列を USED 列に替え、そのコアの上限が数えている単位で出す。

   | コア                         | 値            | 上限のキー       | 表示の例           |
   | ---------------------------- | ------------- | ---------------- | ------------------ |
   | agy                          | `extra.steps` | `max_steps`      | `24/80 steps`      |
   | codex                        | `extra.items` | `max_items`      | `21/120 items`     |
   | cline                        | `num_turns`   | `max_iterations` | `38/40 iterations` |
   | copilot_cli・copilot・cursor | `num_turns`   | `max_turns`      | `21/80 turns`      |
   | claude                       | `num_turns`   | 並べない         | `21 turns`         |

   上限の記録が無い古い実行は `24 steps` のように値だけ出す。値が無ければ `-`。

3. トークンを「新規の入力・キャッシュの読み取り・出力・合計」に分けて出す。冒頭の「合計:」の行と `--iteration` の両方。`--iteration` では `max_total_tokens` も並べる。
4. ツールの失敗を出す。表の下に「ツールの失敗: 反復 02 で 7 件（replace_in_file 7）」、`--iteration` に同じ件数と内訳。

## 読むべきファイル・実行推奨Grep

**今の表示と記録を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/runs.py` — `_print_run_header`・`_iteration_row`・`_print_iteration_warnings`・`_print_result`、コアごとの表の先例 `TRANSCRIPT_CORES`
- 読む: `workflow/agentflow/src/agentflow/common/run_record.py` — `save_call`（`_last_call` が `result.json` に入る）・`save_result`
- 読む: `workflow/agentflow/src/agentflow/common/loop.py` — `save_call` を呼ぶ `execute`
- 読む: `workflow/agentflow/src/agentflow/common/config.py` — `Resolved.limits`（dict か dataclass）と `with_limit`（`--max-turns` の上書き）

**記録の形を確認するため（優先度: 中）**

- Grep: `tool_errors|tool_failures`（`cores/`） — cline・agy は `ツール名: メッセージ` のリスト、copilot_cli は件数だけの `tool_failures`
- Grep: `TURNS|num_turns`（`workflow/` 全体の `.md`・`.py`） — 列名を参照している文書とテスト

## 触るファイル

`workflow/agentflow/` から。

- 変更: `src/agentflow/common/run_record.py`・`common/loop.py` — `limits` の保存
- 変更: `src/agentflow/runs.py` — 表示
- 変更: `src/agentflow/common/test_run_record.py`・`common/test_loop.py`・`src/agentflow/test_runs.py`
- 変更: `AGENTS.md` — 「実行記録」の `result.json` の行と「記録の読み方」
- 変更: `dogfood/backlog.md` — 済んだ 2 件を「済」へ移す

## 決定事項・注意点／落とし穴

- `limits` は、上書き後の値を dict にして保存する（`--max-turns` が効いた値になる）。`None` の項目（cline の `max_cost_usd` の省略）は落とす。`save_call` の引数は省略可能にする（既存のテストは渡していない）。
- コアごとの違いは `runs.py` の表 1 つにまとめる。`Core` の属性にすると、SDK の無い環境で記録だけ読む使い方でもコアの読み込みが要る。コアを足したときの漏れは、登録済みの全コアが表にあることを確かめるテストで防ぐ。
- 内訳の式はコアで違う。表示する合計は、内訳が分かるコアでは内訳の和にする（古い agy の記録も、ほかのコアと比べられる値になる）。

  | コア               | 新規の入力                                             | キャッシュの読み取り      |
  | ------------------ | ------------------------------------------------------ | ------------------------- |
  | claude             | `input_tokens` ＋ `cache_creation_input_tokens`        | `cache_read_input_tokens` |
  | codex              | `input_tokens` − `cached_input_tokens`                 | `cached_input_tokens`     |
  | copilot_cli・cline | `input_tokens` − `cache_read_tokens`                   | `cache_read_tokens`       |
  | agy                | `input_tokens`                                         | `cache_read_tokens`       |
  | cursor・copilot    | 出さない（入力にキャッシュを含むかが未確認）。合計だけ | 出さない                  |

- 引き算が負になる記録と、式に要るキーが欠けた記録は内訳を出さず、合計だけにする。copilot_cli はセッションの記録が読めないと `output_tokens` だけになり、式どおりだと新規の入力が 0 に見える。
- 実行全体の内訳は反復ごとの内訳を足す。`meta.json` の `totals.usage` は、コアが混在するとキー名と意味が混ざるので使わない。内訳の分からない反復が混じれば、合計だけにする。
- `meta.json` の `totals` の形は変えない。古い agy の記録では `--json` の合計と表示の合計が違うので、`AGENTS.md` に書く。
- ツールの失敗は、件数の多い順に `ツール名 件数` で出す。名前は最初の `: ` より前。copilot_cli は名前が無いので件数だけ。claude・codex・cursor・copilot は失敗を記録していないので、`--iteration` では「記録なし」とし、0 件と区別する。cline・agy・copilot_cli は 0 件のときキー自体が無いので、こちらは 0 件と出す。ただし `status` が `timeout` の結果は共通層が作り、失敗の件数が入らないので「記録なし」にする。
- 1 件でも出す。copilot_cli は成功した 13 反復のうち 12 反復で失敗があり行が長くなるが、実行ごとに 1 行にまとめるので邪魔にならない。
- `--json` は `result` にそのまま `limits` が増えるだけで、既存のキーは変えない。
- claude の `--iteration` には「`max_turns` とは数え方が違う（並列のツール呼び出しも数える）」と添える。

### 実行中に判明した変更

- テストの対象を `workflow/agentflow/src` に絞った。`workflow/agentflow` だと、gitignore 済みの `logs/codex_home/` にあるプラグインのテストまで集めてエラーになる。
- FB の実行記録 3 件（`6a98`・`9c5c`・`b7fa`）の表示は、下の「完了の確認」の値と一致した。`9c5c` は反復 3 にも失敗が 1 件ある。

### 足すテスト

- 表: 上の 7 コアの使用量、上限の記録が無い実行、値が無い実行
- 内訳: 5 コア分の式、コアの混在、負になる記録、キーの欠けた記録、内訳の無いコア
- ツールの失敗: 複数のツール名、copilot_cli の件数だけの記録、0 件、記録しないコア、タイムアウト
- 保存: dataclass と dict の上限、`--max-turns` の上書き

### 完了の確認

- `uv run pytest workflow/agentflow/src` が通る。
- FB が引用した実行記録（別リポジトリの worktree。残っていれば）を `--log-dir` で読み、次を確かめる: `6a98` の使用量が 12・12・14 steps、合計が 263,023（86,444 ＋ 176,579）。`9c5c` の反復 2 に失敗 7 件。`b7fa` が 19・17 items。記録は読むだけで変えない。

## ルール更新ポイント

- `AGENTS.md` の「記録の読み方」に、USED の単位（claude だけ上限と並べない理由）・トークンの内訳・ツールの失敗の行を足す。`runs show` のコメントの「ターン」も直す。
- `AGENTS.md` の「コアを足す手順」に、`runs.py` の使用量・内訳の表へ足すことを書く。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「上限の記録」「表示」の 2 項目、2 コミット。
