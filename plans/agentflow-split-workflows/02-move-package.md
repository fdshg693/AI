---
type: Plan Step
---

# Step 2: ワークフローを agentflow_workflows に移す

## やること

`src/agentflow/workflows/` を `src/agentflow_workflows/` に `git mv` し、コアからワークフローへの import をテストで禁止する。実物のワークフローを使うコアのテストも移す。

## 読むべきファイル・実行推奨Grep

**参照の直し漏れを防ぐため（優先度: 高）**

- Grep: `agentflow\.workflows|agentflow/workflows|\]\([^)]*workflows/|\]\((\.\./)+common/`（`workflow/`・`maintenance/`・`registry/`・`skills/`。`dogfood/findings/` の過去の記録は変えない）

## 触るファイル

### 新規

- `src/agentflow_workflows/test_cli.py` — `src/agentflow/test_cli.py` のうち実物のワークフローを使うテスト
- `src/agentflow_workflows/test_config.py` — `common/test_config.py` のうち `config.example.toml` を読むテスト
- `src/agentflow/test_layering.py` — 依存の向きの検査

### 変更

- `src/agentflow_workflows/` 一式（移動と import の置き換え、相対リンク）
- `pyproject.toml`、`AGENTS.md`、`config.example.toml`（参照があれば）、`src/agentflow/common/`・`cores/` の `AGENTS.md`
- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` — 起動するモジュール名と、古い base の検査

## 決定事項・注意点／落とし穴

- 依存の向きは `agentflow_workflows → agentflow`。テストを含む `src/agentflow/**/*.py` の import を調べ、`agentflow_workflows` があれば落とす。
- `pyproject.toml` の entry points と `agentflow_workflows/` のフォルダが一致することをテストする。インストール済みのメタデータではなく `pyproject.toml` を読む。
- dogfood の `--runner worktree` は `PYTHONPATH` で worktree の `src` を先に見せる。新しいパッケージも同じ `src` にあるので動くが、entry points はメインの venv のものになる。移動より前の commit を base にすると、ワークフローはメインの新しいコード、コアは worktree の古いコードという混成で動きうるので、worktree に `agentflow_workflows` が無ければ起動前に止める。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`、`src/agentflow_workflows/AGENTS.md`

## 作業単位

- [x] パッケージの移動、テストの振り分け、依存の向きの検査、文書と dogfood の追随

## 進め方

- **実行主体**: メイン。
- 検証: Step 1 と同じテスト、`uv run agentflow list` と 3 ワークフローの `--help`、入れ直さないままのグローバルの `agentflow list`、リンク切れの検査。
