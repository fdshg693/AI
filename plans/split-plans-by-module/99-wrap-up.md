---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [ ] ほかの端末（`windows`・`windows2`・`wsl`・`claude-cloud`）で、ユーザーが `just links-clean` → pull・`main` の取り込み → `just links-sync` を行う必要がある（Step 3 の後、Step 4 の前）
- [ ] `just versions-check` が、`agent-compat` の生成フック `skill_usage_tracker.py` の `requires-python = ">=3.9"` で失敗する（`53aeb19` で入った。本プランの変更ではない）。CI の同じ検査も落ちる

## 完了記録
