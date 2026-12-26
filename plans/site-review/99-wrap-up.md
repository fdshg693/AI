---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- `skills-site` の `ai-chat-apps` の詳細ページに、壊れたリンクが 5 件ある（`SKILL.md` の中の `chatgpt.md` などへの相対リンクが 404）。`site-review map` で見つけた。直していない。
- `workflow/agentflow` のテストは、Windows では 13 件失敗する。どれも元からで、期待する値のパスの区切り（`/` と `\`）の違いによる。直していない。
- AI の利用上限・過負荷での待ち方（待つ秒数、やり直す回数、解ける時刻の扱い）が、`workflow/site-review/site_review/ai.py` と `maintenance/auto-refactor/auto_refactor/agents.py` でほぼ同じ形になっている。agentflow の共通層へ移す候補。
- 台帳に、同じ問題が別の番号で残っていた。どの画面にもある部品の同じ問題は、画面の種類をまたいで 1 件にまとめるようにした（2026-12-26 にユーザーが了承）。`ai-bot` で重複は減った。別の問題（K13 と K30）を 1 件にした例が出たので、`duplicates` に挙がったものだけをまとめるようにし、K30 を元に戻した。直した形は、実サイトではまだ流していない。

## 完了記録

（最後のステップで書く）
