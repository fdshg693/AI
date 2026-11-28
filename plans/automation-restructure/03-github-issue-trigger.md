---
type: Plan Step
status: implementing-done
---

# 03 ISSUE トリガーを automation へ移し、実行内容から切り離す

## やること

- `issue_agent` の監視部分（`check.py`・`attempt_store.py`・`github_ops.py` の監視用関数・`config.py` の `MonitorConfig`）を `automation/triggers/github_issue/` に移し、責務ごとに分ける。
  - `config.py`: `repository`（`owner/repo`）、`allowed_logins`、`routes`（`label` と `CommandSpec` の組の一覧）、`max_issues_per_cycle`、`state_db_path`、`log_dir`。
  - `github.py`: `list_issues_with_label`・`get_last_label_actor`・`get_collaborator_logins` と、`gh` 呼び出しの小さな共通関数。
  - `authorize.py`: 旧 `_is_authorized`。
  - `attempts.py`: 旧 `AttemptStore`。CLI 部分は `cli.py` へ移す。
  - `poll.py`: 旧 `check_once`・`process_issue`。routes の順にラベルを検索し、認可・試行の記録・runner での起動・結果の記録を行う。
  - `cli.py`: `automation issue poll --config <yaml>`、`automation issue attempts {show,reset} --config <yaml> <issue_number>`。
- トリガー値に `repository`・`issue_number`・`label` を公開する。
- 次を廃止する: `[execution]` 省略時の既定 worker（`sys.executable -m issue_agent.worker`）、`supported_tool_labels` と未対応ラベルへの返信、`ISSUE_AGENT_*` による上書き、`scripts/check.ps1`。
- 設定例 `config/github-issue.example.yaml` を作る。routes の例に `tool:claude-code` → `python -m issue_to_pr --repository {trigger: repository} --issue-number {trigger: issue_number}` と、引数を表示するだけのコマンドを載せる。`timer.example.yaml` に ISSUE 監視ジョブ（`automation issue poll`）の例を足す。
- `issue_agent` 側から移した監視コードとテストを削除する（worker 側は 04 で扱う）。

## 読むべきファイル

優先度高（移す処理の挙動を保つため）:

- `workflow/schedule/issue-agent/issue_agent/check.py` — 周期の上限（起動を試みた件数で数える）、試行開始の原子的な記録、未認可のスキップ
- `workflow/schedule/issue-agent/issue_agent/attempt_store.py` — スキーマ、2 段階の記録、`--show`/`--reset`
- `workflow/schedule/issue-agent/issue_agent/config.py` — `MonitorConfig`・`Execution`・`_prepare`・環境変数の上書き
- `workflow/schedule/issue-agent/issue_agent/github_ops.py`

優先度中:

- `workflow/schedule/issue-agent/tests/test_{check,attempt_store,config,github_ops}.py`
- `workflow/schedule/issue-agent/README.md` の「既存の監視を切り替える」— 05 の移行手順の元にする

## 触るファイル

- `workflow/automation/automation/triggers/github_issue/{__init__,config,cli,github,authorize,attempts,poll}.py`（新規）
- `workflow/automation/automation/cli.py`（変更）— `issue` サブコマンドを登録
- `workflow/automation/AGENTS.md`（変更）— 02 で作った「新しいトリガーを追加する」の手順に沿って `github_issue` の節とトリガー値を足す。import 境界のテスト（`tests/test_import_boundaries.py`）は `triggers/` 配下を自動で検査するので変更不要
- `workflow/automation/config/github-issue.example.yaml`（新規）、`config/timer.example.yaml`（変更）
- `workflow/automation/.gitignore`（変更）— `config/github-issue.yaml`、`data/`
- `workflow/automation/tests/github_issue/`（新規、旧テストから移す）
- `workflow/schedule/issue-agent/issue_agent/{check,attempt_store}.py`・`scripts/check.ps1`・対応するテスト（削除）
- `workflow/schedule/issue-agent/issue_agent/{config,github_ops}.py`（変更）— 監視専用の部分を削除
- `workflow/automation/AGENTS.md`・`README.md`（変更）— ISSUE トリガーの節

## 決定事項

- 1 つの設定ファイルは 1 リポジトリを監視する。複数リポジトリは設定ファイルと timer のジョブを増やして組む。試行記録のキーは今と同じ ISSUE 番号のままにし、既存の `state.db` をそのまま使えるようにする。リポジトリごとに DB を分けることを AGENTS.md に書く。
- 1 つの ISSUE に route のラベルが複数付いている場合も、試行記録は ISSUE 単位で 1 回なので、routes の先頭に近いラベルの route だけが起動する。今の `tracked_tool_labels` の順序の扱いと同じ。
- `timeout_seconds` は route ごとの `CommandSpec` に持たせる（旧 `limits.worker_timeout_seconds`）。省略を許すと止まらない周期ができるため、github_issue の route では必須にする。
- 相対パス（`state_db_path`・`log_dir`・`cwd`）は設定ファイルのディレクトリ基準にそろえる（旧: `issue-agent` のディレクトリ基準）。timer の `cwd` と同じ規則にするため。
- 未対応ラベルへの返信は、トリガーが特定のアクションのラベル体系（`tool:`）を知る原因なので廃止する。必要になったら、返信するだけのコマンドを route につなぐ。
- 監視が GitHub に書き込む処理はなくなる（読み取りだけになる）。
- 注意: `poll` は timer から `automation timer run` → runner → `automation issue poll` → runner → アクションの 2 段で起動される。タイムアウト時に孫プロセスまで止まるよう、timer 側のジョブの `timeout_seconds` を route の `timeout_seconds` × `max_issues_per_cycle` より長くする必要がある。設定例と README に書く。

## ルール更新ポイント

- `workflow/automation/AGENTS.md` に「github_issue のトリガー値 `repository`・`issue_number`・`label`」「1 設定 1 リポジトリ、DB をリポジトリごとに分けること」「新しいトリガーの追加手順（`triggers/<name>/` を作り、runner だけに依存し、トリガー値を AGENTS.md に書く）」を書く。

## 進め方

メインのエージェントが進める。TODO は「config・github・authorize・attempts の移設」「poll と CLI」「設定例」「issue-agent からの削除とテスト」の 4 つ。

## 実行中に判明した変更

- テストファイル名は AGENTS.md の規則に合わせて `tests/github_issue/test_github_issue_*.py` にした。
- `issue-agent/pyproject.toml` の `automation` 依存は、`uv.lock` を壊さないよう 04 で外す（03 時点で import はない）。
- `timer.example.yaml` の監視ジョブは、アンブレラの `.venv` の Python で `-m automation.cli issue poll` を起動する形にした。
