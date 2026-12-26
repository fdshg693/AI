---
type: Plan Step
---

# 最後のステップ: 報告事項と完了記録

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] 各端末で `uv tool uninstall agentflow` のあと、アンブレラのルートで `uv tool install --editable "workflow/agentflow-workflows[claude]"`（ほかのコアも使うなら extra を足す）。古い `agentflow` は pull すると動かなくなる → 報告のみ（この Mac は済み。手順は `docs/integrations/cli-tools.md` にもある）
- [x] ほかの端末では、手元の `config.toml`・`.env`・`logs/` を `workflow/agentflow/` から `workflow/agentflow-workflows/` へ、自動リファクタの `config.toml` を `workflow/auto-refactor/` から `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/` へ移す。`logs/` には codex と copilot のログインも入っている → 報告のみ（この Mac は済み）
- [x] コア（`agentflow`）は登録ツールでなくなったので、版は自動で上がらない → ルールに追記済み: `maintenance/docs/tool-conventions.md`
- [x] `dogfood.py` は、モデルを呼ばずに worktree の作成・起動・検証・片付けだけを確かめた。有料のモデルでは流していない → 報告のみ
- [x] `okf-spec` の `WRITING_REPO.md` の例示に古いパスが残っていた → このステップで直した（`skills/`）
- [x] アンブレラのルートから `uv run pytest workflow/agentflow-workflows` を流すと、手元の `logs/codex_home/` にあるプラグインのキャッシュのテストも拾って 2 件失敗する。`--directory workflow/agentflow-workflows` なら通る → 対応しない（通る流し方が `workflow/agentflow-workflows/AGENTS.md` にある）
- [x] `agent-compat` の `a8e493b` は `sourcemap.json` が古く、`agent-tooling` の `test_builder.py` が 2 件落ちる → 解消（`3493f40` で全 836 件が合格）。アンブレラのポインタを進めれば直る
- [x] CI での `auto-refactor-tests` の時間は未確認 → 報告のみ（次の PR で見る。260 秒を超えるとジョブのサマリーに警告が出て、月次の CI 時間レポートにも載る）

## 残っているコミット

- **残り**: アンブレラの 1 コミット。対象は [Step 1 の一覧](01-split-packages.md#残っているコミット)と `maintenance/scripts/tests/test_check_repo_tool_relations.py`（新規）。`skills` のポインタには、このステップの修正も入る
- **止まっている理由**: `agent-compat` で別の作業（`agent-hook-kit` の移行）が進行中で、未コミットの変更がある（2026-12-26 21 時半ごろ）。フックは、全サブモジュールが未コミットの変更なしで、ポインタと同じ `HEAD` にあることを求める
- **再開条件**: `agent-compat` に未コミットの変更が無いこと。`agent-compat` と `skills` のポインタ、`hook-distribution.md` の変更を一緒に入れてよいか、ユーザーの返事があること
- **コミットの前に確かめたこと**: 作業ツリーの状態で、`agentflow` 422 件・`agentflow-workflows` 383 件・`skill-tools` 1399 件・`maintenance/scripts` 591 件が合格。登録・設定・モデル・版・リンク・`uv.lock` の検査も合格
- **そのあと**: `完了記録` を書き、プランを削除してよいかをユーザーに聞く

## 完了記録
