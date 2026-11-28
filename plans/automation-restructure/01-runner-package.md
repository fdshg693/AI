---
type: Plan Step
status: implementing-done
---

# 01 稼働中の登録を止め、runner を独立したサブパッケージにする

## やること

- 現在の登録（macOS の LaunchAgent、Windows のタスク）、`jobs.yaml`、`issue-agent/config.toml`・`.env`、`data/state.db`・`data/logs/` の控えを取る。全ジョブを `enabled: false` にした YAML で旧 `ai-schedule sync` を実行し、登録を解除する。旧 CLI はこのステップで消えるので、先に解除しておく。
- `workflow/schedule/ai-schedule` を `workflow/automation` へ `git mv` し、モジュール `ai_schedule` を `automation` に改名する。
- `runner.py` と `_windows_process.py` を `automation/runner/` に分ける。引数の解決（`command.py`）とプロセス実行（`process.py`・`process_windows.py`）を分け、`RunResult` の標準出力への中継とログファイル保存を `output.py` にまとめる（今は `cli.run` と `issue_agent.check._run_issue` に分かれている）。
- `command`・`cwd`・`timeout_seconds` をまとめた `CommandSpec` を `command.py` に追加する。`cwd` の解決（設定ファイル基準）と、ディレクトリを含む相対の実行ファイルを `cwd` 基準にする処理も `CommandSpec` に移す（今は `cli.run` の中にある）。
- `issue-agent` の import を `automation.runner` に直し、`pyproject.toml` のパス依存を `../../automation` にする（04 までの暫定）。

## 読むべきファイル

優先度高（分割の境界を決めるため）:

- `workflow/schedule/ai-schedule/ai_schedule/runner.py` — `resolve_argv`・`run_command`・SIGTERM の扱い
- `workflow/schedule/ai-schedule/ai_schedule/cli.py` の `run` — `cwd` と実行ファイルの解決、終了コードの変換（124、128-n）
- `workflow/schedule/issue-agent/issue_agent/check.py` の `_run_issue` — ログ保存の書式
- `workflow/schedule/ai-schedule/tests/test_runner.py`

優先度中（登録解除の手順を確認するため）:

- `workflow/schedule/ai-schedule/README.md` の「macOS で登録する」「Windows で登録する」

実行推奨 Grep:

- `rg -n "ai_schedule" /Users/seiwan/C/AI --glob '!**/.venv/**'` — module 名の参照箇所（plist・schtasks の `-m ai_schedule.cli` も含む）

## 触るファイル

- `workflow/schedule/ai-schedule/` → `workflow/automation/`（`git mv`）
- `workflow/automation/automation/runner/{__init__,command,process,process_windows,output}.py`（新規、旧 `runner.py`・`_windows_process.py` から分割）
- `workflow/automation/automation/{config,cli,macos_launch_agent,windows_task}.py`（変更）— import 先の更新だけ。分割は 02
- `workflow/automation/pyproject.toml`（変更）— name・description・packages.find・console script（`automation`）
- `workflow/automation/tests/runner/test_command.py`・`test_process.py`（旧 `test_runner.py` を分割）
- `workflow/schedule/issue-agent/issue_agent/{check,config}.py`・`pyproject.toml`（変更）— import と依存のパス
- アンブレラの `pyproject.toml`・`uv.lock`（変更）— `exclude` のパス、lock の再生成

## 決定事項

- 登録の解除と控えは、コードを変える前に行う。登録済みのジョブは同期時の Python・YAML と `-m ai_schedule.cli` を絶対パス・module 名で参照しているため、改名した瞬間に起動できなくなる。Windows のマシンでは、pull する前に同じ解除を行う。
- このステップでは CLI のサブコマンド構成と OS の識別子を変えない（02 で変える）。テストは import 先の変更だけで通す。
- `output.py` は「出力を親の stdout/stderr へ中継する」「1 ファイルへ保存し、起動エラー・タイムアウトの説明を末尾に足す」の 2 関数だけを持つ。結果の解釈（成否・試行記録）は呼び出し側に残す。
- 注意: `process_windows.py` は `os.name == "nt"` のときだけ import する現在の遅延 import を保つ。macOS・Linux でのテスト収集を壊さないため。

## ルール更新ポイント

- `workflow/automation/AGENTS.md` の「ファイル構成」を runner の分割に合わせる。全面的な書き換えは 02・03 で行う。

## 進め方

メインのエージェントが進める。TODO は「登録の解除と控え」「`git mv` と改名（1 コミット）」「runner の分割と `CommandSpec`」「issue-agent の import 更新とテスト」の 4 つ。

## 実行中に判明した変更

- 登録の解除と控え: 稼働中の登録がなかったため省いた（ユーザー確認済み。`launchctl list`・`~/Library/LaunchAgents` に該当なし）。05 の再登録では控えから戻すものはない。
- `Job.command_spec()` で `CommandSpec` を組み立て、`cli.run` の `cwd`・実行ファイルの解決を `CommandSpec.resolve` に移した。`Job` のフィールド構成自体は 02 で `TimerJob` に置き換える。
- runner の import の向きを検査する `tests/runner/test_imports.py` を先に追加した（02・03 でトリガー側の検査を足す）。
