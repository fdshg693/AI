---
type: Plan Step
status: implementing-done
---

# Step 1: 実行 ID・実行ディレクトリ・イベントと反復ごとの記録

> [00-overview.md](00-overview.md) の最初のステップ。

## やること

反復ワークフローの起動ごとに `run_id` を振り、`agent.jsonl` の各行に `run_id` / `iteration` を足す。`logs/runs/<run_id>/` に、起動条件と終わり方（`meta.json`）、全イベント（`events.jsonl`）、反復ごとの状態の写しとプロンプト・結果（`iterations/NN/`）を残す。起動時と終了時に `run_id` と実行ディレクトリを 1 行で表示する。

## 読むべきファイル・実行推奨Grep

**差し込む場所を確認するため（優先度: 高）**

- 読む: `wrapper/common/loop.py` — 1 反復の順序（`prepare` → `run_agent` → 状態判定 → `after_run` → `made_progress`）と、終了コード 0/1 を返す 4 か所（`prepare` の 0/1・異常終了・停滞・上限）。ここに終わり方の理由を付ける
- 読む: `wrapper/common/run.py` — `run_agent()` が `run_log.build_record()` で行を作り `finally` で書く流れ。`on_event` の受け渡し
- 読む: `wrapper/common/run_log.py` — 行のキー一覧。足すキーの位置
- 読む: `wrapper/workflows/todo_runner/todo_runner.py` の `run()` — `prepare` の中で `read_and_clear_handoff()` が NEXT.md を消すこと（写しは `prepare` の前に取る必要がある）

**テストの書き方を確認するため（優先度: 高）**

- 読む: `wrapper/workflows/conftest.py` — `run_workflow` / `log_file` フィクスチャ。`log_file` は一時ディレクトリ
- 読む: `wrapper/workflows/test_contract.py` — 共通の振る舞いを全ワークフローに掛ける書き方（`_LOOPS` / `_WORKFLOWS`）
- 読む: `wrapper/common/test_loop.py` — `run_loop` 単体のテストの組み方（`FakeCore` の台本）

**影響範囲を確認するため（優先度: 中）**

- 読む: `wrapper/workflows/todo_detail_runner/todo_detail_runner.py` の `run()` と `run_loop` の呼び出し — 同じ配線を入れる。state ファイルは `todo.json` / `NEXT.md` / `RESULT.json`（名前の定数は `constants.py` / `result.py`）
- 読む: `wrapper/workflows/minimal_agent/minimal_agent.py` — `run_agent` を直接呼ぶ。今回は配線しない（`run_id` は null のまま）
- Grep: `build_record\|log_file` in `wrapper/` — 行のキーや `log_file` を前提にしているテスト・コアが他にないか

## 触るファイル

### 新規

- `wrapper/common/run_record.py` — `new_run_id()`、`RunRecorder`（実行ディレクトリの作成、`meta.json` の開始時・終了時の書き込み、`events.jsonl` への追記を包んだ `on_event`、反復ディレクトリへの state の写し・プロンプト・結果の保存、合計コスト・トークンの集計）、`RunContext`（`run_id` と `iteration`。`run_agent` に渡す小さな値）
- `wrapper/common/test_run_record.py` — 上の単体テスト

### 変更

- `wrapper/common/run_log.py` — `build_record()` に `run_id` / `iteration` / `workdir` を足す（無いときは null）
- `wrapper/common/run.py` — `run_agent()` に省略可能な `run_context` を足し、行に入れる
- `wrapper/common/loop.py` — `run_loop()` に省略可能な `recorder` を足す。反復の前後で state を写し、プロンプト・結果を保存し、`on_event` を `events.jsonl` 付きで包み、終わり方（`stop_reason`）と終了コードを `finish` で書く
- `wrapper/workflows/todo_runner/todo_runner.py` — `run()` で `RunRecorder` を作り（目標・CLI 引数・解決したモデル・workdir・state ファイル名）、`run_loop` に渡す。起動時に `run_id` と実行ディレクトリを表示
- `wrapper/workflows/todo_detail_runner/todo_detail_runner.py` — 同じ配線（state ファイルは 3 つ）
- `wrapper/workflows/test_contract.py` — `_LOOPS` に、`agent.jsonl` の行の `run_id` と `logs/runs/<run_id>/meta.json` の `run_id`・`exit_code`・`stop_reason` が揃うテストを足す
- `wrapper/common/test_loop.py` / `test_run.py` — `recorder` / `run_context` の有無の両方
- `wrapper/workflows/conftest.py` — `capture_stdout` で、起動時・終了時の `run_id` と実行ディレクトリの行を `<run_id>` / `<run_dir>` に置き換える（時刻と乱数を含むため）
- `wrapper/workflows/todo_runner/test_output.py` / `todo_detail_runner/test_output.py` — 標準出力を完全一致で比べているので、期待値に置き換え後の 2 行を足す
- `wrapper/workflows/todo_runner/test_todo_runner.py` — 実行ディレクトリの中身（`before/` / `after/` / `prompt.md` / `result.json`）を確かめるテスト

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                                                                                                                                        | 理由                                                                                                                                                                                                                                                                                                                                                  |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `run_id` は `YYYYMMDDTHHMMSSZ-<workflow>-<4 桁の 16 進>`（UTC）                                                                                                                                                                                                                                                                                                                                                             | 名前順が時刻順になり、ワークフロー名が見える。`agent.jsonl` の `ts` も UTC なので揃う。乱数部で同じ秒の別実行と衝突しない                                                                                                                                                                                                                             |
| 実行ディレクトリは `log_file.parent / "runs" / run_id`（`log_file` 省略時は `paths.LOG_FILE`）                                                                                                                                                                                                                                                                                                                              | テストの `log_file` が一時ディレクトリなので、引数を増やさずにテストの書き込み先も一時ディレクトリになる                                                                                                                                                                                                                                              |
| `RunRecorder` はワークフローの `run()` が作って `run_loop()` に渡す（`run_loop` の中では作らない）                                                                                                                                                                                                                                                                                                                          | `run_loop` は目標・CLI 引数・解決したモデルを知らない。`recorder=None` なら今までどおり（`test_loop.py` の既存テストはそのまま通る）                                                                                                                                                                                                                  |
| state の写しは反復の前（`prepare` を呼ぶ前）と後（`after_run` の後。`after_run` を呼ばない異常終了の回は `run_agent` の後）に取り、`iterations/NN/before/`・`after/` に置く                                                                                                                                                                                                                                                 | `todo_runner` の `prepare` が NEXT.md を消すので、前の写しは `prepare` より前でないと取れない。`todo_detail_runner` は `after_run` の中で RESULT.json を todo.json に反映してから RESULT.json を消すので、後の写しは `after_run` の後でないと反映後の状態が写らない（RESULT.json は消える前に写すため、`run_agent` の直後に `agent/` として別に写す） |
| 1 反復の順序を `prepare` → `run_agent` → 結果の保存・`agent/` の写し → 成功なら `after_run` → `after/` の写し →（Step4 の検証）→（Step3 のコミット）→ 異常終了なら中断 → `after_run` の戻り値で前進判定、に組み替える                                                                                                                                                                                                       | 今は `after_run(result)` と `made_progress` が 1 式。`after_run` を先に呼んで戻り値を持っておけば、コミットと検証が両ワークフローとも反映後の状態を見る                                                                                                                                                                                               |
| `iterations/NN/` には `prompt.md`・`system_prompt.md`（実際に渡したもの）と `result.json`（`AgentResult` の要約: status・terminal_reason・model・session_id・usage・cost_usd・violations）も置く                                                                                                                                                                                                                            | 「何を渡して何が返ったか」を反復単位で読めるようにする。`system_prompt.md` は毎回同じでも小さいので毎回書く（違いが出たときに気づける）                                                                                                                                                                                                               |
| `meta.json` には目標・argv・ワークフロー・コンポーネントごとのエイリアスとコア・`config.toml` の SHA-256・workdir・開始時の Git の `HEAD` とブランチと共通 Git ディレクトリ（`git rev-parse --git-common-dir`。workdir が Git 管理下のときだけ）・開始/終了時刻・`exit_code`・`stop_reason`・合計（反復数・`cost_usd`・トークン）を書く。`config.toml` の中身は写さない。Git の項目はこのステップで入れ、Step3 では足さない | 秘密情報は `.env` に分ける規約だが、写さなくてもハッシュで設定の違いは分かる。共通 Git ディレクトリは、worktree を片付けた後に `runs.py` がコミットを探す先（Step2）                                                                                                                                                                                  |
| argv と `config.toml` のパスは `run()` が持っていないので、`run()` に省略可能な `invocation`（argv と設定ファイルのパス）を足し、`main()` から渡す。省略時は null                                                                                                                                                                                                                                                           | `run()` の中で `sys.argv` を読むと、テストでは pytest の引数が記録される                                                                                                                                                                                                                                                                              |
| `stop_reason` は `all_done` / `prepare_stopped` / `agent_failed` / `stagnant` / `max_iterations` / `cancelled` / `error`（Step3・4 で `commit_failed` を足す）                                                                                                                                                                                                                                                              | `run_loop` の 4 つの return と例外を区別する。`prepare` が 0 を返したら `all_done`、1 なら `prepare_stopped`                                                                                                                                                                                                                                          |
| `finish` は `try/finally` で必ず呼ぶ。Ctrl+C・キャンセルは `cancelled` を書いてから再送出する                                                                                                                                                                                                                                                                                                                               | 中断した実行こそ後から見たい。`run_agent` の例外の扱い（`cancelled` / `failed` を行に書いて再送出）と揃える                                                                                                                                                                                                                                           |
| `events.jsonl` の各行は `ts` / `iteration` / `kind` / `text`。`print_event` の表示はそのまま残す                                                                                                                                                                                                                                                                                                                            | 表示と記録を分ける。ワークフローが `on_event=None` を渡したとき（テスト）も記録はする                                                                                                                                                                                                                                                                 |
| `minimal_agent` は配線しない                                                                                                                                                                                                                                                                                                                                                                                                | 反復しないので反復ディレクトリの意味が薄い。ドッグフーディングの対象外                                                                                                                                                                                                                                                                                |
| ディスクの掃除（古い実行ディレクトリの削除）は作らない                                                                                                                                                                                                                                                                                                                                                                      | 量が問題になってから考える。`logs/` ごと消せば消える                                                                                                                                                                                                                                                                                                  |

- `agent.jsonl` の既存の行は `run_id` を持たない。読む側（Step2）は欠けていても動くようにする。
- 合計は `RunRecorder` が `run_loop` から受けた `AgentResult` で足し上げる（`run_agent` が例外を投げた回は数えない）。`cost_usd` が null のコア（codex）は合計も null にし、0 と混ぜない。
- `RunRecorder` のファイル書き込みの失敗（ディスクなど）でワークフローを止めるかは、止める（例外のまま）。記録が取れないなら回す意味が無い。
- 中身が欠けた反復ディレクトリができる: `prepare` が 0/1 を返した回は `before/` だけ、コアが例外を投げた回は `after/`・コミットが無い（差分は workdir に残る）。`runs.py`（Step2）とスキルの片付け手順（Step5）は欠けたファイルを前提に書く。

## ルール更新ポイント

- `wrapper/common/AGENTS.md`: ファイル一覧に `run_record.py`（`RunRecorder` / `RunContext` / `new_run_id`）を足す
- `wrapper/workflows/AGENTS.md`「ワークフローを足すとき」: 反復するワークフローは `RunRecorder` を作って `run_loop` に渡す、`test_output.py` では `run_id` の行を置き換えて比べる
- `wrapper/AGENTS.md`「機能 → 置き場所」の表: 実行記録 → `common/run_record.py`
- `wrapper/AGENTS.md`: 「構成と依存の向き」の common の一覧に `run_record.py`、「ワークフローの書き方」に「反復するワークフローは `RunRecorder` を作って `run_loop(recorder=)` に渡す」、新しい節「実行記録」（`logs/runs/<run_id>/` の中身の一覧）
- `docs/coding-conventions.md` §7: 「反復するワークフローは起動ごとに実行 ID を振り、1 呼び出し 1 行のログと、起動単位の記録（条件・状態の推移・終わり方）をその ID で結ぶ」を 1 行足す

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「`run_record.py` とその単体テスト」「`run_log` / `run` / `loop` への配線とテスト」「2 ワークフローへの配線と契約テスト・ドキュメント」の 3 項目。テストはアンブレラのルートで `uv run pytest workflow/wrapper`。

## 実行中に判明した変更

- `run()` に足したのは `invocation` ではなく `argv` だけ。`config.toml` のパスは `Config.path` にあるので、`run()` が `config.path` を `RunRecorder` に渡す
- `agent/` の写しは todo_detail_runner に限らず全ワークフローで取る（`run_loop` が一律に呼ぶ。todo_runner では `after/` と同じ中身になる）
- `recorder.start()`（開始行の表示）と `finish()`（終了行の表示）は `run_loop` が呼ぶ。開始行はワークフローのヘッダ（作業ディレクトリ・モデル）の後に出る。表示は `実行 ID: <run_id>（記録: <run_dir>）` と `実行 ID: <run_id> 終了（exit_code=N stop_reason=R）`
- `meta.json` の `components` は起動時ではなく、反復ごとに使ったコンポーネント（エイリアス・コア）を足していく（todo_detail_runner は回ごとにコンポーネントが変わるため）。`cancelled` / `error` のときの `exit_code` は null、`error` に例外の要約を入れる
- `run_loop` の本体は `_iterate`（`(終了コード, stop_reason)` を返す）に分けた。`recorder=None` なら記録の手順は全部飛ばす
