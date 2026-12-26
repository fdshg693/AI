---
type: Plan
status: implementing-in-progress
steps:
  01-workflow-registry: done
  02-move-package: done
  99-wrap-up: paused
---

# agentflow のコアとワークフローの分離 実装プラン - 概要

## 要件

- `agentflow` パッケージはコア（`common` / `cores` / CLI / `runs`）だけを提供し、個々のワークフローを知らない。
- 今の 3 ワークフローは、コアを使う側のパッケージ `agentflow_workflows` に移す。
- 別のパッケージのワークフローも、コアを変えずに `agentflow <name>` と `[workflows.<name>]` で使える。
- コマンド名・引数・設定・実行記録の形式は変えない。

対象外: todo 駆動ループ（`common/todo.py`・`handoff.py`・`loop.py`・`run_todo_loop`）の切り出し、配布パッケージ（`pyproject.toml`）の分割。

## 実装ステップ

1. [01-workflow-registry.md](01-workflow-registry.md) — ワークフローを entry points で見つけるようにし、コアから固定の登録表と `WORKFLOW_SPECS` を消す
2. [02-move-package.md](02-move-package.md) — `agentflow/workflows/` を `agentflow_workflows/` に移し、逆向きの import をテストで禁止する
3. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                                           | 理由                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------- |
| entry points のグループ `agentflow.workflows` で見つける。値は起動対象・説明・`WorkflowSpec` を持つ軽い宣言（`WorkflowEntry`） | 一覧と設定の検証のために、ワークフロー本体を import しなくて済む                                                           |
| todo 駆動ループはコアの機能として残す                                                                                          | 利用者が todo 系の 2 つだけで、抽象化の形を決める材料が無い。todo 以外の反復ワークフローを作るときに切り出す               |
| `pyproject.toml` は 1 つのまま                                                                                                 | 分けると `skill-tools tools install agentflow` とバージョン合わせの手間が増える。import の向きを直しておけば後で分けられる |
| `load_config(workflows=...)` と `agentflow.common.config.WorkflowSpec` は残す                                                  | コアだけを使う `maintenance/auto-refactor` が使っている                                                                    |
| 旧 import パス `agentflow.workflows.*` の互換は残さない                                                                        | リポジトリ内の利用は dogfood スクリプトの 1 か所だけ                                                                       |

- entry points はインストール時のメタデータから読む。版上げ前から editable で入れている `agentflow` は、入れ直すまでワークフローが 1 つも見つからない。その場合は入れ直しのコマンドを出して止まるようにし、各端末で入れ直す。
- entry points は Step 1 から最終の場所 `agentflow_workflows.entries` を指す。Step 2 ではソースだけが変わるので、入れ直しは各端末で 1 回で済む。

## 変更/新規ファイル一覧

### 新規

- `workflow/agentflow/src/agentflow/common/workflow_registry.py` とそのテスト
- `workflow/agentflow/src/agentflow_workflows/`（`entries.py` は Step 1、残りの移動と `test_cli.py`・`test_config.py` は Step 2）

### 変更

- `workflow/agentflow/`（`pyproject.toml`・`AGENTS.md`・`config.example.toml`・`src/agentflow/cli.py`・`common/config.py`・コアのテスト・各 `AGENTS.md`）
- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py`
- `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md` — 入れ直しの説明
- `uv.lock` とサブモジュールのポインタ（コミットのフックが更新）

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`: 構成、依存の向き、入れ直しが要る場合
- `src/agentflow/common/AGENTS.md`: `workflow_registry.py`
- `src/agentflow_workflows/AGENTS.md`: ワークフローの足し方（登録先、入れ直し）

## 進め方

- **実行主体**: メインエージェントが順に進める。
- `auto-refactor-found-bugs` の Step 1 が `cores/claude/` を変える。互いに待つ必要は無いが、`test_claude_core.py` が重なるので、着手前とコミット前に `git status` を見て、他者の変更はステージしない。
- アンブレラにも他者のステージ済みの変更（`workflow` のポインタ・`registry/models.yaml`）が残っている。無くなるまでアンブレラのコミットはしない。
