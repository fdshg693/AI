---
type: Plan Step
status: ready
---

# 01 名前空間パッケージにする

## やること

- `common/` `cores/` `workflows/` `runs.py` `test_runs.py` を `src/workflow_wrapper/` 配下へ `git mv` する（AGENTS.md・CLAUDE.md・テスト・`cores/cline/bridge/`・`todo.json.example` も一緒に）
- `src/workflow_wrapper/__init__.py`、`workflows/__init__.py`、各ワークフローのフォルダの `__init__.py` を新規作成する（今は `workflows/` 側に無い。相対 import・importlib モードでのモジュール名・setuptools のパッケージ検出に要る）
- import を `workflow_wrapper.` 起点に書き換える。対象は `common`／`cores`／`_paths` に加え、ワークフローのモジュールを名前で import しているテスト（`workflows/test_contract.py` の `import todo_runner` など、各 `test_*.py` の `from todo_runner import ...`）。ワークフロー内の兄弟モジュール（`constants`・`prompts`・`result`・`todo_state`）は相対 import にする
- `CORE_MODULES` の値を `workflow_wrapper.cores.<name>` にする。テストの monkeypatch の文字列パスも直す
- `pyproject.toml` の `packages = []` をやめ、src レイアウトで `workflow_wrapper` をパッケージとして載せる
- 各 `_paths.py`、wrapper 直下の `conftest.py`、`workflows/conftest.py` と各ワークフローの `conftest.py` のうち `sys.path` を操作する部分を削除する（fixture は残す）。`cores/cline/bench_startup.py` の `sys.path` 操作も削除する
- cline bridge の移動に合わせてアンブレラの `pnpm-workspace.yaml` を直し、`pnpm install` で `pnpm-lock.yaml` を再生成する
- 移動したパスへのリンク・記述を直す: `wrapper/AGENTS.md` 内の相対リンク、`workflows/AGENTS.md`、`workflow/docs/coding-conventions.md` の `wrapper/common/config.py` へのリンク、アンブレラの `README.md`・`README_EN.md` の bridge のパス
- アンブレラで `uv sync` → `uv run pytest workflow/wrapper` が通ることを確認する。`python -m workflow_wrapper.workflows.todo_runner.todo_runner --help` が動くことも確認する

## 読むべきファイル

- 優先（衝突の理由を把握）: `workflow/wrapper/pyproject.toml` の `[tool.setuptools]` のコメント、アンブレラ `pyproject.toml` の `[tool.pytest.ini_options]`（importlib モードを使う理由）
- 優先（書き換え範囲）: `rg -n "^\s*(from|import) (common|cores|workflows|_paths|constants|prompts|result|todo_state|todo_runner|todo_detail_runner|minimal_agent)\b" -g '*.py' workflow/wrapper`
- 文字列での参照: `rg -n '"(common|cores|todo_runner|todo_detail_runner|minimal_agent)\.' workflow/wrapper`（`CORE_MODULES`、monkeypatch の対象）
- `sys.path` の操作: `rg -n "sys\.path" workflow/wrapper`（conftest・`_paths.py`・`bench_startup.py`）
- 移動するパスへの参照: `rg -n "wrapper/(common|cores|workflows|runs\.py)" -g '!**/logs/**' workflow README.md README_EN.md pnpm-workspace.yaml`
- cline bridge: `cores/cline/bridge_client.py`（`BRIDGE_DIR` が `__file__` 基準であること）

## 触るファイル

- 移動: `workflow/wrapper/{common,cores,workflows,runs.py,test_runs.py}` → `workflow/wrapper/src/workflow_wrapper/`
- 新規: `src/workflow_wrapper/__init__.py`、`src/workflow_wrapper/workflows/__init__.py`、`src/workflow_wrapper/workflows/{minimal_agent,todo_runner,todo_detail_runner}/__init__.py`
- 変更: `workflow/wrapper/pyproject.toml`、移動したすべての `.py`（import）、`src/workflow_wrapper/common/registry.py`（`CORE_MODULES`）、`src/workflow_wrapper/cores/cline/bench_startup.py`
- 削除: `workflows/*/_paths.py`、`workflow/wrapper/conftest.py`、`workflows/conftest.py` と各ワークフローの `conftest.py` のうち `sys.path` の部分
- 文書: `workflow/wrapper/AGENTS.md`、`src/workflow_wrapper/workflows/AGENTS.md`、`workflow/docs/coding-conventions.md`
- アンブレラ: `pnpm-workspace.yaml`、`pnpm-lock.yaml`（再生成）、`README.md`、`README_EN.md`

## 決定事項

- `common/paths.py` の `WRAPPER_ROOT` は、移動で `parents` の段数が変わる。このステップでは段数だけ直し、「`workflow/wrapper/`（pyproject のある場所）を指す」意味を保つ。解決のしかたは 03 で変える
- 非 editable インストールでは `todo.json.example` などのデータファイルと bridge の `node_modules` が同梱されない。対象外なので、AGENTS.md に一言書くだけにする
- 注意: `node_modules` は Git で追跡していないので、`git mv` で bridge を移しても旧パスに残る。移動後に旧 `cores/cline/bridge/node_modules` を消し、アンブレラで `pnpm install` し直す。消すのは、cline コアを使う実行（dogfood など）が動いていないときにする
- 注意: 古い `__pycache__` と `workflow_wrapper.egg-info` が残っていると、import が旧パスに解決されうる。移動後に削除してから `uv sync` する
- 注意: 大量に移動するので、同時に作業しているエージェントと衝突しやすい。着手前に `git -C workflow status` がクリーンであること、作業ブランチが最新であることを確かめる。dogfood の worktree が動いていないことも確かめる

## ルール更新ポイント

- `workflow/wrapper/AGENTS.md`: 構成図と「`_paths.py` で `sys.path` に入れる」の説明を、`workflow_wrapper` パッケージの説明に置き換える
- `workflows/AGENTS.md`: `_paths.py`・conftest の説明を削除し、「ワークフロー内は相対 import、外からは `workflow_wrapper.workflows.<name>`」を追記する

## 進め方

- メインエージェントが 1 人で進める。移動・import の書き換え（sed で機械的に置換し、残りを手で直す）・テストの修正は、途中の状態ではテストが通らないので 1 コミットにまとめる。文書のリンク修正とアンブレラ側の変更は別コミットにする
