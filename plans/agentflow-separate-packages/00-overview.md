---
type: Plan
status: implementing-in-progress
steps:
  01-split-packages: done
  02-core-without-todo: done
  03-auto-refactor: done
  99-wrap-up: in-progress
---

# agentflow（コア）と、それを利用するものを分ける 実装プラン - 概要

## 要件

- `workflow/agentflow/` は、使われるだけのコア（ライブラリ）にする。
- コアを利用するものは、`auto-refactor` も含めてすべて `workflow/agentflow-workflows/` に置く。
- コアは利用側を知らない。探さない、起動しない、名前も `todo.json` も出てこない。
- 起動するコマンドは利用側が持つ。コアはコマンドを持たない。

## 完成形

```text
workflow/
├─ agentflow/                      コア（ライブラリ。コマンドなし）
│   ├─ pyproject.toml
│   └─ src/agentflow/              cores、1 回の実行、反復の枠組み、記録の読み書き、設定の検証
│
└─ agentflow-workflows/            コアを利用するもの
    ├─ pyproject.toml              agentflow に依存。コマンドはここで定義する
    ├─ config.example.toml
    ├─ dogfood/
    └─ src/agentflow_workflows/
        ├─ cli.py                  入口
        ├─ minimal_agent/
        ├─ todo/                   todo.json / NEXT.md の処理（下の 2 つが使う）
        ├─ todo_runner/
        ├─ todo_detail_runner/
        └─ auto_refactor/          workflow/auto-refactor/ から移す
```

依存は `agentflow-workflows → agentflow` の一方向だけ。`workflow/auto-refactor/` は無くなる。

| 今                                             | 変更後                                      |
| ---------------------------------------------- | ------------------------------------------- |
| `agentflow todo_runner ...`                    | `agentflow-workflows todo_runner ...`       |
| `agentflow runs show ...`                      | `agentflow-workflows runs show ...`         |
| `auto-refactor run ...`                        | `agentflow-workflows auto_refactor run ...` |
| `just auto-refactor run ...`                   | 変わらない（中身だけ差し替える）            |
| `agentflow` コマンド、`auto-refactor` コマンド | 無くなる                                    |

## ユーザーの決定（2026-12-26）

- Step 1 の実装を承認。Step 2 以降は、前のステップの報告の後に指示を受けて始める。
- `auto-refactor` は今のフォルダに残さず、利用側へ移す。
- `auto-refactor` コマンドは消す。コアの `agentflow` から起動する形にはしない。
- todo の処理はコアから出す。
- 前回の 2 コミットの扱いは、作業しやすいほうでよい。

## 実装ステップ

1. [01-split-packages.md](01-split-packages.md) — 利用側のパッケージを作り、3 ワークフローとコマンドを移す
2. [02-core-without-todo.md](02-core-without-todo.md) — todo の処理をコアから出す
3. [03-auto-refactor.md](03-auto-refactor.md) — `auto-refactor` を利用側へ移す
4. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                    | 理由                                                                                                                     |
| ------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| 前回作った entry points の仕組み（`common/workflow_registry.py`）は消す                                 | コアがワークフローを探して起動するための仕組みで、コアが起動しないなら要らない。一覧は利用側の `cli.py` に普通の表で持つ |
| 前回の 2 コミットは戻さず、その上で直す                                                                 | import とテストの切り分けは使い回せる。後に別のコミットも載っている                                                      |
| 設定の形（`WorkflowSpec`、`common/config.py` に置く）は、利用側が `load_config` に渡す                  | コアが利用側の名前を知らずに済む。`auto-refactor` が今している使い方と同じ                                               |
| 記録の読み書き（`run_record.py`・`core_views.py`）はコア、`runs.py` は丸ごと利用側                      | 記録の形式はコアのもの。`runs.py` は表示とコマンドだけなので分けない                                                     |
| コアは `repo-tools.yaml` に登録しない。登録ツールの整合チェックは、コマンドを持たない依存を対象から外す | 登録はコマンドを持つツールの一覧。コアを登録すると版数の契約テストが成り立たない                                         |
| `dogfood/`・設定の見本・手元の `config.toml` / `.env` / `logs/` は利用側へ移す                          | どれもワークフローを動かすためのもの                                                                                     |
| `.agentflow/`・`~/.config/agentflow/`・`AGENTFLOW_*` の名前は変えない                                   | 名前を変えると、ほかのリポジトリに置いた設定と過去の記録が読めなくなる                                                   |

## 変更/新規ファイル一覧

- 新規: `workflow/agentflow-workflows/`
- 削除: `workflow/auto-refactor/`（移動）
- 変更: `workflow/agentflow/`、`workflow/.claude/skills/agentflow-dogfood/`、`workflow/_plugin/workflow-tools/`、`workflow/README.md`、`workflow/docs/`
- 変更（アンブレラ）: `pyproject.toml`、`uv.lock`、`justfile`、`registry/`、`docs/integrations/`、`maintenance/`（文書・テスト・`scripts/skill/check/`・スキル）、`README.md`、`tools/skill-tools/tests/`

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`（コアだけの説明にする）、`workflow/agentflow-workflows/AGENTS.md`（新規）、`workflow/README.md`、`maintenance/docs/repo-layout.md`

## 進め方

- **実行主体**: メインエージェント。承認の後にプランのレビューを 1 回受け、指摘を直してから着手する。
- ステップごとに止まって報告する。
- `auto-refactor-found-bugs` の Step 1 が、Step 3 で移すファイルを変える。着手前に状態を確かめ、進行中なら終わるのを待つ。
