---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-split-build-py.md](01-split-build-py.md) — agent-tooling の `build.py` を役割ごとに分ける
- [x] [02-transaction-frame.md](02-transaction-frame.md) — skill-tools のトランザクションの枠を 1 つにする
- [ ] [03-run-target-stages.md](03-run-target-stages.md) — upstream-docs-sync の `run_target` を段階ごとに分ける
- [ ] [04-core-views.md](04-core-views.md) — agentflow の `runs.py` からコアごとの読み方を切り出す
- [ ] [05-agy-process-event.md](05-agy-process-event.md) — agy コアの `_process_event` をイベントごとに分ける

# リファクタ候補 5 件 実装プラン - 概要

> ラフプラン: [rough/01-candidates.md](rough/01-candidates.md)。`just analyze` の上位から選んだ 5 件を、挙動を変えずに直す。

## 要件

- CLI の出力・終了コード・エラー文言・書き出すファイル・生成物を変えない。変えるのはコードの置き場所と関数の分け方だけ。
- 既存のテストで固定されていない動作は、直す前にテストを足し、直す前のコードで通ることを確かめる。
- 行数や複雑度の数字だけを理由に分けない。

## 実装ステップ

5 つは互いに依存しない。途中で止めても、済んだステップだけで完結する。番号は推奨の順で、入れ替えてよい。

1. [01-split-build-py.md](01-split-build-py.md) — 分け目がはっきりしていて、`generate-check` で結果を機械的に確かめられる
2. [02-transaction-frame.md](02-transaction-frame.md) — 効果が大きいが復旧に関わる。テストを先に足す
3. [03-run-target-stages.md](03-run-target-stages.md) — テストが無いので、足すところから始める
4. [04-core-views.md](04-core-views.md) — 関数の移動が中心
5. [05-agy-process-event.md](05-agy-process-event.md) — 1 ファイルの中で終わる

## 主要な決定事項

| 決定                                                                       | 理由                                                                                                       |
| -------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| 1 → 5 の順に進め、5 件とも対象にする                                       | ラフプランの推奨順。独立しているので、途中で優先度が変わっても並べ替えられる                               |
| `cline-adapter-split` との依存は書かない                                   | 同じ `agent-compat` だが別パッケージで、触るファイルが重ならない。どちらが先でもよい                       |
| 01 では再 export を残さず、テストの import を直す                          | `build.build` を import しているのは `test_builder.py` だけ。残すと、定義の場所が 2 つあるように見える     |
| 02 の枠はコンテキストマネージャにし、manifest の書き込みは呼び出し側に残す | 既存のテストが `installer.write_manifest` を差し替えて失敗を起こしている。枠に移すと差し替えが効かなくなる |
| 03 のテストは `maintenance/scripts/tests/` に置く                          | CI の `workspace-tests` はここを流す。スキルの隣に置くと、どの CI でも流れない                             |
| 「テストの追加」「移動」「関数の分割」はコミットを分ける                   | 移動だけのコミットなら、動作が同じことを差分で確かめやすい                                                 |

### 着手前のテストの状態（2026-12-21、WSL）

完了の判定は、この状態から失敗が増えていないことで行う。

| 対象                   | コマンド（実行場所）                              | 結果                             |
| ---------------------- | ------------------------------------------------- | -------------------------------- |
| agent-tooling          | `just test`（`agent-compat/hooks/agent-tooling`） | 714 成功・2 スキップ・**5 失敗** |
| agent-tooling の生成物 | `just generate-check`（同上）                     | 差分なし                         |
| skill-tools            | `uv run pytest -q`（`tools/skill-tools`）         | 857 成功・4 スキップ             |
| agentflow              | `uv run pytest -q src`（`workflow/agentflow`）    | 582 成功                         |
| maintenance            | `uv run pytest -q`（`maintenance/scripts`）       | 307 成功・1 スキップ             |

- agent-tooling の 5 失敗はこのプランと無関係で、ここでは直さない。すべて `tests/test_agent_mailbox.py`。`test_offline` の 4 件は、接続拒否を期待するところでタイムアウトになる。`test_kilo_ts_sidecar_behaviour` は、テストの中で mise の `node` shim が見つからずに落ちる。
- agentflow は `src` を付ける。付けないと、`logs/codex_home/` に入った Codex プラグインのテストまで集めてエラーになる。

## 変更/新規ファイル一覧

（役割と読むべきファイルは各ステップを参照）

### 新規

- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/entries.py`・`inliner.py`・`hook_specs.py`
- `tools/skill-tools/tests/test_transaction_failures.py`
- `maintenance/scripts/tests/test_upstream_docs_sync.py`
- `workflow/agentflow/src/agentflow/core_views.py`

### 変更

- `agent-compat/hooks/agent-tooling/` — `agent_tooling/hooks/build/build.py`・`tests/test_builder.py`・`agent_tooling/hooks/AGENTS.md`・`agent_tooling/hooks/agents/__init__.py`
- `tools/skill-tools/skill_tools/install/` — `transaction.py`・`installer.py`・`link_install.py`
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`
- `maintenance/docs/hook-distribution.md`・`maintenance/docs/skill-tools-contract.md`
- `skills/plugins/cc-knowledge/skills/writing-hooks/SKILL.md`
- `workflow/agentflow/` — `src/agentflow/runs.py`・`src/agentflow/test_runs.py`・`src/agentflow/cores/agy/core.py`・`src/agentflow/cores/agy/test_agy_core.py`・`AGENTS.md`・`dogfood/backlog.md`

## ルール更新ポイント

- `agent_tooling/hooks/AGENTS.md`・`maintenance/docs/hook-distribution.md`・`maintenance/docs/skill-tools-contract.md`・`skills` の `writing-hooks/SKILL.md`（Step 1）: `ENTRIES` の場所を `build/entries.py` に直す
- `workflow/agentflow/AGENTS.md`（Step 4）: コア追加の手順の参照先を `core_views.py` に直す
- `maintenance/docs/static-analysis.md` の「大きくてもそのままにするもの」: 直した後も 500 行を超え、そのままにすると決めたファイルを書く（Step 1 の `inliner.py`、Step 3 の `refresh_and_diff.py`、Step 4 の `runs.py`、Step 5 の agy の `core.py` が候補。直した後の行数で判断する）

## 進め方

- **TODO化**: 1 ステップを 1 つの TODO にし、ステップの「進め方」にあるコミットを子項目にする。
- サブモジュールを触るステップ（1・2・4・5）は、サブモジュールの中でコミットしてから、アンブレラでポインタを更新する。手順は `maintenance/plugin/skills/committing/SKILL.md`。
- 各ステップの終わりに `just analyze` を流し、対象の関数・ファイルの数字が下がったことを確かめる。新しいファイルは `git add` してからでないと解析されない。
