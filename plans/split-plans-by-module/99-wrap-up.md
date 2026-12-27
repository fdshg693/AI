---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [ ] ほかの端末（`windows`・`windows2`・`wsl`・`claude-cloud`）で、ユーザーが `just links-clean` → pull・`main` の取り込み → `just links-sync` を行い、`git -C <submodule> check-ignore plans/AGENTS.md` が何も返さないことを確かめる必要がある（Step 4 は移行の前に進めた。2026-12-27 ユーザー了承。移行が済むまで、Step 4 で移した・分割した 4 つのプランと、Step 5 で移した・分割した 3 つのプラン（`agent-hook-kit`・`auto-refactor-improvements`・`auto-refactor-found-bugs`）をほかの端末で編集しない。手順は `maintenance/docs/repo-layout.md` の「共有していた `plans/` からの移行」）
- [ ] Windows の Junction での移行は未確認。最初の Windows 端末で、手順の後にアンブレラの `git status plans/` に差が無いことを見る
- [ ] `just versions-check` が、`agent-compat` の生成フック `skill_usage_tracker.py` の `requires-python = ">=3.9"` で失敗する（`53aeb19` で入った。本プランの変更ではない）。CI の同じ検査も落ちる

## 完了記録
