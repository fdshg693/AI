---
type: Plan Step
status: implementing-done
---

# 02 時刻トリガーをファイル単位で分割し、名前を汎用化する

## やること

- `config.py`・`cli.py`・`macos_launch_agent.py`・`windows_task.py` を `automation/triggers/timer/` に移し、責務ごとに分ける。
  - `config.py`: `Schedule`（旧 `JobSchedule`）と `TimerJob`。`TimerJob` は `name`・`enabled`・`schedule` と `CommandSpec` を持つ。
  - `fire.py`: 旧 `cli.run` の本体。ジョブを探し、`job_name`・`started_at` のトリガー値を作って runner に渡し、終了コードを返す。
  - `sync.py`: 望ましい状態（有効なジョブ）と登録済みの差分を計算し、OS のバックエンドへ振り分ける。今 `cli.sync` に直書きされている Windows の作成・更新・削除のループをここに移す。
  - `backends/schtasks.py`・`backends/launchd.py`: OS ごとの登録・照会・削除。両方に「登録一覧の取得」と「差分の適用」の同じ形の入口を持たせる。
  - `cli.py`: `sync`・`list`・`run` の引数処理と表示だけ。
- `automation/cli.py` で `automation timer {sync,list,run}` にまとめる（03 で `issue` を足す）。
- 旧 `script`/`args` 形式（PowerShell を直接登録）と `powershell_argv` を削除する。
- OS の識別子を変える: Windows のタスクフォルダ `\Automation\`、macOS のラベル `com.fdshg693.automation.timer.<hash>`、ログ `~/Library/Logs/automation/`、ロックファイル名。スケジューラーが起動するコマンドを `-m automation.cli timer run` にする。
- 設定例を `config/timer.example.yaml` に改名し、`.gitignore` を `config/timer.yaml` に合わせる。

## 読むべきファイル

優先度高（分割と識別子の変更点を確定するため）:

- `workflow/automation/automation/cli.py` — `sync`（Windows の直書き）、`list`、`run`
- `workflow/automation/automation/macos_launch_agent.py` — `LABEL_PREFIX`・`_RUN_ARGS`・`LAUNCH_AGENT_OPTION`・管理対象の判定（ラベル・plist の形式・登録元）
- `workflow/automation/automation/windows_task.py` — `TASK_FOLDER`・`build_run_command`
- `workflow/automation/automation/config.py`

優先度中（テストの移し替えのため）:

- `workflow/automation/tests/test_{cli,config,macos_launch_agent,windows_task}.py`
- `plans/ai-schedule-macos/progress/01-launchd-results.md` — launchd の前提（ラベル・StartInterval の上限・停止）

## 触るファイル

- `workflow/automation/automation/triggers/__init__.py`・`triggers/timer/{__init__,config,cli,fire,sync}.py`（新規、旧ファイルから分割）
- `workflow/automation/automation/triggers/timer/backends/{__init__,schtasks,launchd}.py`（`git mv` してから変更）
- `workflow/automation/automation/cli.py`（変更）— トップレベルの Typer に `timer` を登録するだけにする
- `workflow/automation/config/jobs.example.yaml` → `config/timer.example.yaml`（`git mv` してから変更。旧形式の例を消す）
- `workflow/automation/.gitignore`（変更）
- `workflow/automation/tests/timer/`（旧テストを移して分割）
- `workflow/automation/tests/test_import_boundaries.py`（新規）— `runner` が `triggers` を import しないこと、トリガー同士が import しないことを AST で検査する
- `workflow/automation/AGENTS.md`・`README.md`（変更）— 時刻トリガーの節

## 決定事項

- 差分計算を `sync.py` に一本化し、バックエンドは「今の登録一覧」と「1 件の作成・更新・削除」だけを持つ。launchd 側の「修復」（plist はあるが未ロード）はバックエンドが登録状態として返し、`sync.py` が `repair` の操作に変える。今の `LaunchAgents.sync` のロック・部分失敗後の再同期の挙動は変えない。
- 識別子の変更で、旧ラベル・旧タスクフォルダの登録は管理対象から外れ、`sync` で削除されなくなる。01 で旧 CLI による解除を済ませていることが前提。05 の移行手順にも、旧識別子が残っていないことの確認を入れる。
- `run` の終了コード（起動・設定エラー 1、タイムアウト 124、シグナル 128+n、スキップ 0）は変えない。
- 注意: Typer のサブコマンド化で、`launchd.py` と `schtasks.py` がスケジューラーに登録する引数列（`run --launch-agent -- <config> <job>`）の位置が変わる。生成する plist・`/TR` の文字列をテストで固定する。
- 注意: テストのファイル名が `tests/timer/test_config.py` と `tests/github_issue/test_config.py` のように重なる。アンブレラは `--import-mode=importlib` なので動くが、紛らわしいため `test_timer_config.py` のように接頭辞を付ける。

## ルール更新ポイント

- `workflow/automation/AGENTS.md` に「runner・トリガーの責務」「import の向き（テストで検査）」「timer のトリガー値 `job_name`・`started_at`」を書く。

## 進め方

メインのエージェントが進める。TODO は「`git mv`（1 コミット）」「config・fire・cli の分割」「sync とバックエンドの分割」「識別子と設定例の変更、旧形式の削除」「import 境界のテスト」の 5 つ。

## 実行中に判明した変更

- `TimerJob` は `CommandSpec` を継承した（YAML の `command`・`cwd`・`timeout_seconds` を平たいまま保つため）。`Job.command_spec()` は廃止。
- バックエンドの共通の型（`Change`・`Registered`・`Backend`）は `backends/__init__.py` に置いた（`sync.py` とバックエンドの循環 import を避けるため）。`Registered.definition` が `None`（schtasks）のときは毎回更新する。launchd の「plist のない同名サービス」の検査は `Backend.check_new` として、作成予定のジョブに dry-run でも行う。
- 部分失敗の扱いはバックエンドの `continue_on_error` で分けた（schtasks は続行して最後にエラー表示し終了コード 0、launchd は最初の失敗で終了コード 1）。従来の挙動のまま。
- `tests/runner/test_imports.py` は `tests/test_import_boundaries.py` に移して拡張した。`triggers/` 配下のパッケージを自動で列挙するため、03 の `github_issue` も追加の記述なしで検査対象になる。
