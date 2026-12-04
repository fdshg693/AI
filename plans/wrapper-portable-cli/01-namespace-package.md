---
type: Plan Step
status: implementing-done
---

# 01 `agentflow` へ改名し、名前空間パッケージにする

## やること

- `git mv workflow/wrapper workflow/agentflow` でフォルダを改名する。Git で追跡していないローカルのファイル（`config.toml`・`.env`・`logs/`）は `git mv` では動かないので、手で移す
- 改名に伴う外部の参照を直す: アンブレラの `pyproject.toml`（workspace の members）と `uv.lock`（`uv sync` で再生成）、`registry/local-configs.yaml`（`config.toml`・`.env` のパス）、`maintenance/docs/repo-layout.md`、`README.md`・`README_EN.md`、`workflow/README.md`、`workflow/.links.yaml` の why、`tools/README.md`（tools サブモジュール）、`skills/plugins/coding/skills/okf-spec/WRITING_REPO.md`（skills サブモジュール。スキルの本文なので、その SKILL.md の `meta.version` の要否を確かめる）。コアのエラー文と AGENTS.md の `uv sync --package workflow-wrapper` も `--package agentflow` に直す
- `common/` `cores/` `workflows/` `runs.py` `test_runs.py` を `src/agentflow/` 配下へ `git mv` する（AGENTS.md・CLAUDE.md・テスト・`cores/cline/bridge/`・`todo.json.example` も一緒に）
- `src/agentflow/__init__.py`、`workflows/__init__.py`、各ワークフローのフォルダの `__init__.py` を新規作成する（今は `workflows/` 側に無い。相対 import・importlib モードでのモジュール名・setuptools のパッケージ検出に要る）
- import を `agentflow.` 起点に書き換える。対象は `common`／`cores`／`_paths` に加え、ワークフローのモジュールを名前で import しているテスト（`workflows/test_contract.py` の `import todo_runner` など、各 `test_*.py` の `from todo_runner import ...`）。ワークフロー内の兄弟モジュール（`constants`・`prompts`・`result`・`todo_state`）は相対 import にする
- `CORE_MODULES` の値を `agentflow.cores.<name>` にする。テストの monkeypatch の文字列パスも直す
- `pyproject.toml` の `packages = []` をやめ、src レイアウトで `agentflow` をパッケージとして載せる
- 各 `_paths.py`、agentflow 直下の `conftest.py`、`workflows/conftest.py` と各ワークフローの `conftest.py` のうち `sys.path` を操作する部分を削除する（fixture は残す）。`cores/cline/bench_startup.py` の `sys.path` 操作も削除する
- cline bridge の移動に合わせてアンブレラの `pnpm-workspace.yaml` を直し、`pnpm install` で `pnpm-lock.yaml` を再生成する
- 移動したパスへのリンク・記述を直す: `agentflow/AGENTS.md` 内の相対リンク、`workflows/AGENTS.md`、`workflow/docs/coding-conventions.md` の `wrapper/common/config.py` へのリンク、アンブレラの `README.md`・`README_EN.md` の bridge のパス
- アンブレラで `uv sync` → `uv run pytest workflow/agentflow` が通ることを確認する。`python -m agentflow.workflows.todo_runner.todo_runner --help` が動くことも確認する

## 読むべきファイル

- 優先（衝突の理由を把握）: `workflow/agentflow/pyproject.toml` の `[tool.setuptools]` のコメント、アンブレラ `pyproject.toml` の `[tool.pytest.ini_options]`（importlib モードを使う理由）
- 優先（書き換え範囲）: `rg -n "^\s*(from|import) (common|cores|workflows|_paths|constants|prompts|result|todo_state|todo_runner|todo_detail_runner|minimal_agent)\b" -g '*.py' workflow/agentflow`
- 文字列での参照: `rg -n '"(common|cores|todo_runner|todo_detail_runner|minimal_agent)\.' workflow/agentflow`（`CORE_MODULES`、monkeypatch の対象）
- `sys.path` の操作: `rg -n "sys\.path" workflow/agentflow`（conftest・`_paths.py`・`bench_startup.py`）
- 改名・移動するパスへの参照（アンブレラのルートで）: `rg -n "workflow/wrapper|workflow-wrapper|wrapper/(common|cores|workflows|runs\.py)" --hidden -g '!.git' -g '!**/logs/**' -g '!**/node_modules/**' -g '!plans/**' -g '!**/findings/**'`。`interactive-cli-wrapper` などの無関係な一致は除く
- cline bridge: `cores/cline/bridge_client.py`（`BRIDGE_DIR` が `__file__` 基準であること）

## 触るファイル

- 改名: `workflow/wrapper/` → `workflow/agentflow/`（ローカルの `config.toml`・`.env`・`logs/` は手で移す）
- 移動: `workflow/agentflow/{common,cores,workflows,runs.py,test_runs.py}` → `workflow/agentflow/src/agentflow/`
- 新規: `src/agentflow/__init__.py`、`src/agentflow/workflows/__init__.py`、`src/agentflow/workflows/{minimal_agent,todo_runner,todo_detail_runner}/__init__.py`
- 変更: `workflow/agentflow/pyproject.toml`、移動したすべての `.py`（import）、`src/agentflow/common/registry.py`（`CORE_MODULES`）、`src/agentflow/cores/cline/bench_startup.py`
- 削除: `workflows/*/_paths.py`、`workflow/agentflow/conftest.py`、`workflows/conftest.py` と各ワークフローの `conftest.py` のうち `sys.path` の部分
- 文書: `workflow/agentflow/AGENTS.md`、`src/agentflow/workflows/AGENTS.md`、`workflow/docs/coding-conventions.md`
- アンブレラ: `pyproject.toml`、`uv.lock`（再生成）、`pnpm-workspace.yaml`、`pnpm-lock.yaml`（再生成）、`README.md`、`README_EN.md`、`registry/local-configs.yaml`、`maintenance/docs/repo-layout.md`
- workflow: `README.md`、`.links.yaml`、`agentflow/cores/*/AGENTS.md`・`core.py`（`--package` の名前）
- 他のサブモジュール: `tools/README.md`、`skills/plugins/coding/skills/okf-spec/WRITING_REPO.md`

## 決定事項

- 改名とパッケージ化は同じステップで行う。移動を 1 回で済ませ、import を 2 回書き換えずに済むようにするため
- 注意: アンブレラの venv に入っている旧 dist `workflow-wrapper` は、改名後の `uv sync` で消える。旧名を `uv tool install` で入れていたら `uv tool uninstall workflow-wrapper` する
- `common/paths.py` の `WRAPPER_ROOT` は、移動で `parents` の段数が変わる。このステップでは段数だけ直し、「`workflow/agentflow/`（pyproject のある場所）を指す」意味を保つ。解決のしかたは 03 で変える
- 非 editable インストールでは `todo.json.example` などのデータファイルと bridge の `node_modules` が同梱されない。対象外なので、AGENTS.md に一言書くだけにする
- 注意: `node_modules` は Git で追跡していないので、`git mv` で bridge を移しても旧パスに残る。移動後に旧 `cores/cline/bridge/node_modules` を消し、アンブレラで `pnpm install` し直す。消すのは、cline コアを使う実行（dogfood など）が動いていないときにする
- 注意: 古い `__pycache__` と `agentflow.egg-info` が残っていると、import が旧パスに解決されうる。移動後に削除してから `uv sync` する
- 注意: 大量に移動するので、同時に作業しているエージェントと衝突しやすい。着手前に `git -C workflow status` がクリーンであること、作業ブランチが最新であることを確かめる。dogfood の worktree が動いていないことも確かめる

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: 構成図と「`_paths.py` で `sys.path` に入れる」の説明を、`agentflow` パッケージの説明に置き換える
- `workflows/AGENTS.md`: `_paths.py`・conftest の説明を削除し、「ワークフロー内は相対 import、外からは `agentflow.workflows.<name>`」を追記する

## 進め方

- メインエージェントが 1 人で進める。移動・import の書き換え（sed で機械的に置換し、残りを手で直す）・テストの修正は、途中の状態ではテストが通らないので 1 コミットにまとめる。文書のリンク修正とアンブレラ側の変更は別コミットにする

## 実行中に判明した変更

- `git mv workflow/wrapper workflow/agentflow` はディレクトリごと改名するので、追跡外の `config.toml`・`.env`・`logs/`・bridge の `node_modules` も一緒に移った（手で移す作業は不要だった）
- `pnpm install` は新しいパスの importer を再解決して zod まで上げたため、`pnpm-lock.yaml` はパスの文字列置換だけにし、`pnpm install --frozen-lockfile` で検証した
- アンブレラの素の `uv sync` は extras（各コアの SDK）を外すので、`uv sync --all-extras` で元の状態に戻した
- 名前の統一のため、cline bridge の pnpm パッケージ名（`wrapper-cline-bridge` → `agentflow-cline-bridge`）と copilot_cli の `--log-dir`（`<home>/wrapper-logs` → `<home>/agentflow-logs`）も改名した。`WRAPPER_ROOT` の名前は 03 で解決方法ごと変えるので据え置いた
- `okf-spec/WRITING_REPO.md` は SKILL.md ではなく、バンプ検査の対象外なので `meta.version` は上げていない
- 各ワークフローの AGENTS.md の起動例は、04 を待たずに `python -m agentflow.workflows.<name>.<name>` の形に直した（`cd workflow/wrapper` のままだと手順として壊れるため）。dogfood スキルは 04 まで動かない（`dogfood.py` のパス・`task-ideas.md` の findings へのリンク）
