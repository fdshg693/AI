---
type: Plan Step
---

# 最後のステップ: 報告事項と完了記録

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- 各端末で `uv tool uninstall agentflow` のあと、アンブレラのルートで `uv tool install --editable "workflow/agentflow-workflows[claude]"`（ほかのコアも使うなら extra を足す）。古い `agentflow` は pull すると動かなくなる
- 手元の `config.toml`・`.env`・`logs/` を `workflow/agentflow/` から `workflow/agentflow-workflows/` へ移す（Mac の 1 台は、コマンドの入れ直しも含めて済み）。`logs/` には codex と copilot のログインも入っている
- コア（`agentflow`）は登録ツールでなくなったので、版は自動で上がらない
- `dogfood.py` は、モデルを呼ばずに worktree の作成・起動・検証・片付けだけを確かめた。有料のモデルでは流していない
- `skills/plugins/coding/skills/okf-spec/WRITING_REPO.md` の例示に古いパス `workflow/agentflow` が 1 か所残る（`skills/` が別の作業で編集中だった）
- `uv run pytest workflow/agentflow-workflows` は、手元の `logs/codex_home/` にあるプラグインのキャッシュのテストも拾って 2 件失敗する。`workflow/agentflow-workflows/src` を渡せば通る

## 完了記録
