---
type: Plan Step
---

# Step 1: 利用側のパッケージを作る

## やること

`workflow/agentflow-workflows/` を作り、3 ワークフロー・コマンド・`runs`・`dogfood/`・設定の見本を移す。コアから、コマンドとワークフローを探す仕組みを消す。

## 読むべきファイル・実行推奨Grep

**コアに残る利用側の知識を洗い出すため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/`（`cli.py`・`runs.py`・`common/cli.py`・`common/config.py`・`common/paths.py`・`common/workflow_registry.py`）

**コマンド名とパスの参照を漏らさないため（優先度: 高）**

- Grep: `workflow/agentflow|agentflow (list|runs|help|todo|minimal)|agentflow\.runs|--package agentflow|agentflow_workflows`（アンブレラ全体。過去の記録の `findings/` は中身を変えない）

## 触るファイル

### 新規

- `workflow/agentflow-workflows/`（`pyproject.toml`・`AGENTS.md`・`CLAUDE.md`・`src/agentflow_workflows/`）

### 変更

- `workflow/agentflow/` から移す: `src/agentflow_workflows/`・`src/agentflow/cli.py`・`runs.py`・`common/cli.py`（`run_todo_loop` を含めて丸ごと `command.py` へ）・それらのテスト・`config.example.toml`・`.env.example`・`dogfood/`
- `workflow/agentflow/` から消す: `common/workflow_registry.py`・`[project.scripts]`・entry points
- `workflow/agentflow/` で直す: `common/config.py`（`WorkflowSpec` を持ち、`load_config` の `workflows` を必須にする）・`common/paths.py`・コアの SDK が無いときの案内・`cores/cline/bench_startup.py`
- `agentflow-dogfood` スキル、`agentflow-cli` スキル（使い方とコマンド名）
- `workflow/auto-refactor/`: `scope.toml` の対象外に新フォルダを足す。案内に出すコマンド名を直す
- アンブレラ: `pyproject.toml`、`registry/` の 4 ファイル（`repo-tools`・`local-configs`・`device-setup`・`models`）、`maintenance/scripts/skill/check/check_repo_tool_relations.py` とテスト、`maintenance/docs/`、`maintenance/plugin/skills/`、`docs/integrations/`、`README.md`・`README_EN.md`
- 生成物（手で直さない）: ルートの `repo-tools.yaml`・`ai-tools.yaml`、`device-setup.md`、`.claude-plugin/`、`CATALOG.md`、`uv.lock`

## 決定事項・注意点／落とし穴

- インストールは利用側だけを指定する（`uv tool install --editable "workflow/agentflow-workflows[claude]"`）。`{ workspace = true }` だけで、コアも editable で入る（uv 0.13.15 の一時環境で確認済み。`--with-editable` は不要）。
- `claude`・`codex` などの extra は、利用側にも同じ名前で置き、コアの extra へ渡す。
- コアは自分のフォルダの `config.toml` / `.env` を探さない。利用側が起動時に `paths.py` へ 1 回だけ自分のフォルダを登録する。コアの各実装がエラー文に「探した `.env`」を出すので、引数では渡しきれない。
- `[workflows.*]` は設定に書かれた全テーブルを検証するので、利用側は起動するものだけでなく全ワークフローの形を渡す。
- `uv sync --package agentflow` は利用側のパッケージを venv から消す。コアの案内は、足りない extra の名前だけを伝える。
- コミットは `registry/` を直してから、`workflow/`、アンブレラの順。`workflow/` のフックがアンブレラの作業ツリーの `registry/` を読むため。
- 手元の `config.toml`・`.env`・`logs/` は Git に入っていない。この端末では中身を変えずに移し、ほかの端末での移し方を報告に書く。`logs/` には codex と copilot のログインも入っている。
- 各端末で、古い `agentflow` のアンインストールと、新しいコマンドのインストールが要る。

## ルール更新ポイント

- 両パッケージの `AGENTS.md`、`workflow/README.md`、`repo-layout.md`、`tool-conventions.md`

## 残っているコミット

- **済んだこと**: `workflow/` のコミット（`16688a4`）。アンブレラの変更は作業ツリーにあり、テストと検査は通った（未コミット。一覧は下）。ステップとしては完了
- **残り**: アンブレラのコミットだけ。`workflow` のポインタには Step 2 の `2b483c4` と Step 3 の `3b94092` も含まれる。Step 3 のアンブレラの変更も一緒に入れる（ポインタと `pyproject.toml` が対なので、分けられない）
- **次にやること**: 下のファイルをステージし、`feat` か `refactor` の 1 コミットにする。`.claude-plugin/` の 2 つはフックが作り直す。`registry/models.yaml` にステージ済みの `cores/*/AGENTS.md` の 1 行は別の作業のもの
- **コミットできる条件**: 満たした（2026-12-26 21 時ごろ、`skills/` と `agent-compat/` がコミットされた）。ただしフックは、全サブモジュールのポインタが `HEAD` と同じことを求める。別の作業が進めた `agent-compat`（`7cf9618`。文書は `maintenance/docs/hook-distribution.md` と `plans/agent-hook-kit/06-docs-and-release.md`）と `skills`（`1ef5e09`）が先にコミットされるのを待つか、一緒に入れるかを、ユーザーに確かめる

アンブレラの未コミットの変更: `README.md`・`README_EN.md`・`pyproject.toml`・`uv.lock`・`workflow`・`registry/{ai-tools,device-setup,local-configs,models,repo-tools}.yaml` とルートの生成物 2 つ・`docs/integrations/` の 4 つ・`maintenance/docs/`（`hook-distribution.md` 以外）・`maintenance/plugin/skills/` の 4 つ・`maintenance/scripts/`。Step 3 の分: `.github/workflows/umbrella-check.yml`・`justfile`・`maintenance/docs/`（`index.md` はフックが作り直す）・`plans/auto-refactor-found-bugs/`・`plans/auto-refactor-improvements/`・`plans/agent-hook-kit/12-remove-legacy.md`

## 作業単位

- [x] パッケージ・コマンドの移動と、`workflow/` の中の参照の追随
- [x] アンブレラの登録・チェック・文書の追随

## 進め方

- **実行主体**: メイン。
- 検証: コアだけを入れた環境でコアのテストが通る。利用側を入れた環境で全テストと 3 ワークフローの `--help`、`runs list` が動く。
