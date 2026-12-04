---
type: Plan Step
status: ready
---

# 04 呼び出し元と文書を更新し、別リポジトリで受け入れ確認する

## やること

- dogfood スキルを新しい構成に合わせる（`scripts/dogfood.py`）
  - 起動: `TODO_RUNNER` のパスの直指定をやめ、`python -m workflow_wrapper.workflows.todo_runner.todo_runner` にする。`PYTHONPATH=<worktree>/wrapper/src` を付けて、worktree のコードが動くようにする
  - 検証: `wrapper` プリセットを、`EDITABLE_PRESETS` と同じ型（`PYTHONPATH=<w>/wrapper/src`・`--rootdir`）に変える。01 のあとは、アンブレラの venv に editable で入ったメインのチェックアウトの `workflow_wrapper` が import されるため、そのままだと worktree の変更を検証しなくなる。`WRAPPER_DESELECT` の nodeid も、移動後のパスに直す
  - ログ: `--log-dir` で、ログを worktree ではなくメインのチェックアウトの決まった場所に残す。`RUNS_DIR` と `run_ids_for` も同じ場所を見るようにする。`runs.py show` の案内は `python -m workflow_wrapper.runs show --log-dir ...` にする
  - `SKILL.md` の前提（`wrapper/config.toml と wrapper/.env`）と references の起動例を直し、`meta.version` を上げる（今は 1.0.1。必須）
- 文書の起動例を直す: `wrapper/AGENTS.md`・各ワークフローの AGENTS.md、`workflow/README.md` の wrapper の項（extras 付きのインストール 1 行と `wrapper list`、作業先の `.wrapper/config.toml`）、`wrapper/dogfood/README.md`・`backlog.md`
- `registry/local-configs.yaml` の wrapper のエントリを確かめる（`config.toml`・`.env` が `workflow/wrapper/` 直下のままなら変えない）
- 自動の受け入れテスト（`test_cli.py` に足す）: `tmp_path` に `git init` したリポジトリで、`Registry` に FakeCore を差し込んで `cli.main(["todo_runner", "--commit", ...])` をプロセス内で実行する。`dogfood/accept` ブランチを作ってから走らせ、(1) 結果が `.wrapper/logs/runs/` に記録される、(2) `.wrapper/` がコミットされず `git status` がクリーン、(3) `cli.main(["runs", "list"])` にその実行が出る、ことを確かめる
- 手動の受け入れ確認: 実際に別のリポジトリ（`git init` した一時ディレクトリでよい）で、`uv tool install` した `wrapper` を使う。設定なし → ユーザー共通の設定 → `.wrapper/config.toml` の順に解決が切り替わること、最安のモデルの `minimal_agent` 1 回と `todo_runner --max-iterations 1` が動くことを確かめる
- アンブレラで `uv run pytest workflow/wrapper`・`uv run plans/lint_plans.py plans`・pre-commit が通ることを確かめる。dogfood の `start` → `cleanup` を 1 周させて確かめる

## 読むべきファイル

- 優先: `workflow/.claude/skills/wrapper-dogfood/scripts/dogfood.py`（`TODO_RUNNER`・`RUNS_DIR`・`run_ids_for`・`verify_commands`・`EDITABLE_PRESETS` とそのコメント・`WRAPPER_DESELECT`・`uv run --project` の組み立て・`VIRTUAL_ENV` の扱い）
- 優先: `rg -n "todo_runner\.py|todo_detail_runner\.py|minimal_agent\.py|runs\.py|wrapper/logs" workflow -g '!**/logs/**' -g '!**/findings/**'`（起動例の残り）
- `common/git_step.py` の `check_commit_ready`（`--commit` が `dogfood/` で始まるブランチしか受け付けないこと）
- `maintenance/plugin/skills/committing/SKILL.md`（サブモジュールの 2 段階コミット）

## 触るファイル

- 変更: `workflow/.claude/skills/wrapper-dogfood/{SKILL.md,scripts/dogfood.py,references/*.md}`
- 変更: `workflow/wrapper/AGENTS.md`、`src/workflow_wrapper/workflows/*/AGENTS.md`、`workflow/README.md`、`workflow/wrapper/dogfood/README.md`、`workflow/wrapper/dogfood/backlog.md`、`src/workflow_wrapper/test_cli.py`
- 確認のみ: `registry/local-configs.yaml`
- 変更しない: `wrapper/dogfood/findings/*.md`（過去の記録なので、起動例は当時のまま残す）

## 決定事項

- dogfood は CLI のインストールに頼らず、`python -m` と `PYTHONPATH` で worktree のコードを動かし、検証する。グローバルの `wrapper` やアンブレラの venv の editable インストールが、別のチェックアウトを指していても影響を受けないようにするため
- 自動の受け入れテストは FakeCore で行い、実 API は使わない。実 API を使うのは手動の確認だけで、最安のモデルと `--max-iterations 1` に限る
- `--commit` のブランチ制限（`dogfood/` で始まること）は緩めない。受け入れテストの側で、そのブランチを作る

## ルール更新ポイント

- `workflow/README.md` の wrapper の項に、「他のリポジトリで使う」手順（extras 付きの `uv tool install --editable`、`.wrapper/config.toml`、`.env` の置き場所）を追記する
- `workflow/wrapper/AGENTS.md` の起動例を、すべて `wrapper <workflow>` の形に揃える

## 進め方

- メインエージェントが進める。文書の起動例の洗い出しだけは `Explore` に任せてもよい。コミットは 3 つ: (1) dogfood の更新、(2) 受け入れテスト、(3) 文書。最後に workflow サブモジュールのコミット → アンブレラのポインタ更新
