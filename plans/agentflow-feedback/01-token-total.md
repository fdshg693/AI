---
type: Plan Step
status: implementing-done
---

# 01: agy の合計トークンの数え方をそろえる

## やること

- agy コアの `total_tokens` を、入力＋キャッシュの読み取り＋出力にする。`limits.agy.max_total_tokens` の判定も同じ値を使う。
- 合計にキャッシュの読み取りを含めることを、`AgentResult` の契約として書く。

今の数え方（実行記録とコードで確認）:

| コア               | 合計にキャッシュの読み取りを含むか | 根拠                                                                                        |
| ------------------ | ---------------------------------- | ------------------------------------------------------------------------------------------- |
| claude             | 含む                               | コアが 4 種類を足している                                                                   |
| codex              | 含む                               | `input_tokens` が `cached_input_tokens` を含む                                              |
| copilot_cli・cline | 含む                               | `input_tokens` がキャッシュの読み取りを含む（記録の値の大小と差で確認）                     |
| agy                | **含まない**                       | 10 反復すべてで合計＝入力＋出力。キャッシュの読み取りが入力より大きいので、入力にも入らない |
| cursor・copilot    | 未確認                             | 実 API の記録が無い。このステップでは変えない                                               |

## 読むべきファイル・実行推奨Grep

**数え方と上限の判定を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/cores/agy/core.py` — `normalize_usage`・`_process_event`（`step_update` の累計と `result` の 2 か所で判定する）・`effective_usage`
- 読む: `workflow/agentflow/src/agentflow/cores/agy/test_agy_core.py` — 偽の `agy` が返す usage と、合計の期待値（350・1100）

**契約の書き方を確認するため（優先度: 中）**

- 読む: `workflow/agentflow/src/agentflow/common/interface.py` — `AgentResult` の docstring
- Grep: `max_total_tokens`（`workflow/agentflow/AGENTS.md`・`config.example.toml`）

## 触るファイル

- 変更: `cores/agy/core.py` — `normalize_usage` と `AgyLimits` の docstring
- 変更: `cores/agy/test_agy_core.py`
- 変更: `common/interface.py` — docstring だけ
- 変更: `workflow/agentflow/AGENTS.md`（`### cores/agy`）、`config.example.toml`（`agy` の上限の説明）

## 決定事項・注意点／落とし穴

- 入力か出力があれば、CLI の `total_tokens` を使わず自分で足す。CLI の値に足す形だと、将来 CLI がキャッシュを含めたときに二重に数える。入力も出力も無ければ CLI の値を残す。
- `thinking_tokens` は足さない。実データでは CLI の合計が入力＋出力と一致し、思考は常に出力以下だった。今のコードは合計が無いときだけ思考も足していて実データと合わないので、一緒に直す。
- **最初に、`step_update` の usage にも `cache_read_tokens` があるかを確かめる。** agentflow の記録には `result` の値しか残らないので、`agentflow` 経由では分からない。`build_argv`・`build_settings` と同じ引数で `agy` を直接 1 回起動し（読み取り専用、一時フォルダのファイルを 1 つ読ませる）、`--output-format stream-json` の生の出力で `step_update` と `result` の usage を比べる。
  - この端末では `agy` が PATH に無い。FB の実行で使った設定（`meta.json` の `config.path`）の `[cores.agy] command` を使う。利用枠を使うので、始める前にユーザーに伝える。
  - **ある場合**: 途中の累計も `result` も新しい式で判定する。
  - **無い場合**: 途中の判定は入力＋出力の累計のままになる。`result` が `SUCCESS` なら、合計が上限以上でも `limit_exceeded` にしない（終わった仕事を失敗扱いにしないため）。`test_limit_exceeded_max_total_tokens_from_result` の期待値を変え、途中の上限がほかのコアより緩いことを `AGENTS.md` と `config.example.toml` に書く。
- 同じ上限でも今より早く止まるようになる。記録の 10 反復を新しい数え方に直すと最大 213,168 で、今の例の 20 万を 2 反復が超える。例の引き上げは 03 で行うので、01 だけを push しない。
- 過去の `result.json` は書き換えない。古い agy の記録の合計は 02 の表示側で計算し直す。

### 実行中に判明した変更

- 実 CLI（`agy` 1.6.1、`gemini-4-hydrogen`・effort low）で確認した。`step_update` の usage にも `cache_read_tokens` があり、累計は `result` と一致した（入力 15,342・キャッシュの読み取り 10,724・出力 190、CLI の合計 15,532）。「ある場合」のとおり、途中の累計も `result` も新しい式で判定する。

### 足すテスト

- キャッシュの読み取りが合計に入る。思考は入らない。CLI の `total_tokens` が無くても同じ結果になる
- 入力＋出力では上限未満、キャッシュを足すと上限以上になる `step_update` で `limit_exceeded` になる

### 完了の確認

- `uv run pytest workflow/agentflow/src/agentflow/cores/agy` が通る。

## ルール更新ポイント

- `AGENTS.md` の `### cores/agy` の `limits.agy` に、合計の式と、CLI の `total_tokens` と違うことを書く。0.2.30 以前の記録の合計はキャッシュの読み取りを含まないことも添える。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「実 CLI での確認」と「実装とテスト」の 2 項目。コミットは 1 つ。
