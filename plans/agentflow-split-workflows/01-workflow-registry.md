---
type: Plan Step
---

# Step 1: ワークフローを entry points で見つける

## やること

コアに汎用の登録の仕組みを作り、`WORKFLOW_SPECS` と `cli.py` の固定の登録表への依存を消す。3 ワークフローの宣言は `agentflow_workflows/entries.py` に 1 か所で持つ（起動対象は Step 2 まで `agentflow.workflows.*`）。

## 読むべきファイル・実行推奨Grep

**置き換える箇所を確かめるため（優先度: 高）**

- 読む: `src/agentflow/workflows/registry.py`、`src/agentflow/cli.py`、`src/agentflow/common/config.py`
- Grep: `WORKFLOW_SPECS|WORKFLOWS|load_config\(`

**コアだけの利用者を壊さないため（優先度: 高）**

- 読む: `maintenance/auto-refactor/auto_refactor/settings.py`

## 触るファイル

### 新規

- `src/agentflow/common/workflow_registry.py` — `WorkflowSpec`・`WorkflowEntry`・予約語・探索・遅延 import
- `src/agentflow/common/test_workflow_registry.py`
- `src/agentflow_workflows/__init__.py`・`entries.py`

### 変更

- `pyproject.toml` — entry points
- `src/agentflow/workflows/registry.py` — 削除
- `src/agentflow/common/cli.py` — 入れ直しの案内を共用する
- `AGENTS.md`（「ワークフローを足しても入れ直しは要らない」）、`_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`
- `src/agentflow/cli.py`、`src/agentflow/common/config.py`
- `WORKFLOW_SPECS` を使うテスト（`common/`・`cores/claude`・`cores/codex`・`cores/cline`・`workflows/`・`test_cli.py`）

## 決定事項・注意点／落とし穴

- `load_config` は、設定に書かれたテーブルのワークフローだけ宣言を読み込む。壊れた外部ワークフローが無関係な起動を止めないようにするため。`list` では壊れたものも行を出して続ける。
- `WorkflowSpec` は循環 import を避けるため登録側に置き、`common/config.py` から再公開する。
- 同じ名前が 2 つのパッケージから登録されていたら、どちらかを黙って選ばずエラーにする。予約語（`list` / `runs` / `help`）の登録もエラーにする。
- 探索は `importlib.metadata.entry_points(group=...)` で行う。`distributions()` は同じ配布を `dist-info` と `egg-info` で 2 回返すので、重複の誤検出になる。
- 宣言の読み込みの失敗（`AttributeError` を含む）は `ValueError` に包む。`load_config_or_exit` が捕まえる例外に合わせるため。
- 案内の組み立ては `common/cli.py` に置く。登録側から呼ぶと循環 import になる。
- entry points が 1 つも無い・読み込めない・名前が見つからないときは、インストールが古い可能性と入れ直しのコマンドを出す。入れ直しは extra を落とさないように、入っている extra を並べる。
- コアのテストは、テストの中で定義した spec を使う。

## ルール更新ポイント

- `src/agentflow/common/AGENTS.md`、`src/agentflow/workflows/AGENTS.md`

## 作業単位

- [x] 登録の仕組み・CLI・設定の切り替えと、テスト・文書の更新

## 進め方

- **実行主体**: メイン。
- 検証: `uv run pytest workflow/agentflow/src`、`uv run pytest maintenance/auto-refactor/tests`、`uv run agentflow list`。この端末のグローバルの `agentflow` を、入っている extra を落とさずに入れ直し、`agentflow list` を確かめる。
