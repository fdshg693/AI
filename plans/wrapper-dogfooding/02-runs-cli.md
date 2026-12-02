---
type: Plan Step
status: implementing-done
---

# Step 2: 記録を引く CLI `runs.py`

> [01-run-record.md](01-run-record.md) の続き。Step3・4 で実行ディレクトリに足すもの（コミット・検証結果）も、このステップで表示の枠を用意しておき、各ステップで中身を足す。

## やること

`wrapper/runs.py` に `list` と `show` を作る。スキルと人は、`agent.jsonl` や実行ディレクトリを直接 grep せず、この CLI だけで 1 回の実行を読めるようにする。

- `list [--limit N] [--workflow W]` — 新しい順に `run_id`・ワークフロー・開始時刻・反復数・`stop_reason`・合計コスト・目標の先頭
- `show <run_id|前方一致>` — `meta.json` の要約と、反復ごとの表（コンポーネント・モデル・outcome・ターン数・コスト・`session_id`・コミット・検証結果）
- `show <run_id> --iteration N [--events] [--prompt]` — その反復の詳細（state の前後の差、結果、イベント、渡したプロンプト）
- `show` の末尾に、`session_id` ごとの全文の開き方を出す。claude コアは `uv run agent-logs show claude:<session_id>`（アンブレラの `agent-logs` CLI。思考・ツール呼び出し・結果まで読める）。ネイティブの記録が残らないコア（codex は `ephemeral=True` で `session_id` も null、cline はブリッジ経由で `agent-logs` から見つからない）は「なし（`--events` を見る）」
- `--json` で機械向けの出力（スキルのスクリプトが使う）

## 読むべきファイル・実行推奨Grep

**データの形を確認するため（優先度: 高）**

- 読む: Step1 で作った `wrapper/common/run_record.py` — 実行ディレクトリのレイアウトと `meta.json` のキー（読む側はここの定数を import して、パスを二重に持たない）
- 読む: `wrapper/common/run_log.py` — `agent.jsonl` の行のキー

**エントリスクリプトの置き方を確認するため（優先度: 中）**

- 読む: `wrapper/common/cli.py` — 既存の CLI の書き方（argparse・エラー時の `SystemExit`）
- 読む: `wrapper/conftest.py` — wrapper 直下のテストで `common` を import できる仕組み

**全文の読み方を確認するため（優先度: 中）**

- 読む: `/Users/seiwan/C/AI/agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md` — `agent-logs show` / `search` の使い方と、取れない値の読み方
- 実行: アンブレラのルートで `uv run agent-logs show <過去の claude の session_id の前方一致>` — 2026-12-02 に、`agent.jsonl` の todo_runner の行（`037cf84b`）でプロンプト・思考・ツール呼び出しが読めること、cline の行（`9b69ac0a`）は `session not found` になることを確認済み

## 触るファイル

### 新規

- `wrapper/runs.py` — CLI（`python runs.py list|show`）。`wrapper/` 直下に置くのでスクリプトのディレクトリがそのまま `sys.path` に入り、`_paths.py` は要らない
- `wrapper/test_runs.py` — 一時ディレクトリに作った実行ディレクトリと `agent.jsonl` で `list` / `show` / 前方一致 / 旧ログの行（`run_id` 無し）を確かめる

### 変更

- `wrapper/common/run_record.py` — 読む側が使う小道具（実行ディレクトリの列挙、`meta.json` の読み込み、`agent.jsonl` から `run_id` で行を拾う関数）をここに置き、`runs.py` は表示だけにする

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                                | 理由                                                                                                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 置き場所は `wrapper/runs.py`（`common/` の下でも `workflows/` の下でもない）                                                                                                                                                                                                                                        | ワークフローではない。`common` は workflows・cores から import される層で、エントリスクリプトを置く場所ではない。wrapper 直下なら `cd wrapper && uv run python runs.py ...` で `_paths.py` 無しに動く                                                  |
| ログの場所の既定は `paths.LOG_FILE` とその親の `runs/`。`--log-file` で差し替えられる                                                                                                                                                                                                                               | テストと、worktree 側の wrapper のログを読みたいときのため                                                                                                                                                                                             |
| `agent.jsonl` は全行を読んで `run_id` で絞る（索引は作らない）                                                                                                                                                                                                                                                      | 今は 51 行。数万行になってから考える                                                                                                                                                                                                                   |
| 前方一致が複数に当たったら候補を出してエラー                                                                                                                                                                                                                                                                        | 取り違えを防ぐ                                                                                                                                                                                                                                         |
| 反復ごとのコミットの正は反復ディレクトリの `commit.json`（Step3）。加えて、`meta.json` の共通 Git ディレクトリが残っていれば `git --git-dir <dir> log --all --grep "Run-Id: <id>"` で、今もブランチに残るコミットと、取り込んだコミット（本文の `Dogfood-Run: <id>`）を探す。Git ディレクトリが無ければ検索は飛ばす | 取り込みは squash で、片付け（Step5）で worktree もブランチも消えるので、反復ごとのコミットはトレーラでは追えなくなる。追えるのは取り込み後の 1 コミット（`Dogfood-Run:`）だけ。`--all` を付けるのは worktree の `HEAD` が無くてもブランチから引くため |

- `show` の表は端末幅に収まるよう、目標・テキストは切り詰める。`--json` では切り詰めない。
  | トランスクリプトは `runs.py` で読み込まず、`agent-logs` のコマンドを案内するだけにする | 1 セッションの全文の表示・検索は `agent-logs` が既にやっていて、Claude Code のログ形式の変化にも向こうで追従する。`runs.py` は「1 回の実行 = 複数のセッション＋コミット＋検証」を束ねることだけを持ち、役割を重ねない |
  | `events.jsonl`（Step1）はコアによらず残す | codex・cline はネイティブの記録が無く、`events.jsonl` が唯一の流れの記録になる （全文を残す改善は [wrapper-native-logs](../wrapper-native-logs/rough/01-initial-idea.md) で後回し） |

- `agent-logs` は PATH に無い（2026-12-02 時点）。案内するコマンドは `uv run --project <umbrella> agent-logs ...` の形にする。

## 実行中に判明した変更

- `show` は前方一致で当たらなければ末尾一致も試す（`show b56e` のように末尾の 16 進だけで引ける）。前方一致だと日付から打つ必要があり使いにくかった
- `commit.json` / `verify.json` は Step3・4 の前なので、`runs.py` が読むキー（`hash` / `subject` / `insertions` / `deletions`、`ok` / `tail`）を先に決め、[03](03-commit-step.md)・[04](04-verify-step.md) の「触るファイル」に書いた
- 確認: 実 API（haiku、$0.05）で `todo_runner` を 1 回回し、`list` / `show` / `--iteration 1 --events` と、案内した `agent-logs show claude:<session_id>` で全文が開けることを確かめた（2026-12-02）。claude の extra が venv に無かったので `uv run --package workflow-wrapper --extra claude` で入れた

## ルール更新ポイント

- `wrapper/AGENTS.md`: Step1 で作る「実行記録」節に `runs.py` の使い方（3 つのコマンド例）を足す。「jsonl を直接読まずに `runs.py` を使う」と書く

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「読む側の小道具とテスト」「`runs.py` の表示とドキュメント」の 2 項目。終わったら、過去の実行（Step1 の後に `FakeCore` ではなく実 API で 1 回 `todo_runner` を回したもの、または契約テストの一時ディレクトリ）で `show` を目で確かめる。
