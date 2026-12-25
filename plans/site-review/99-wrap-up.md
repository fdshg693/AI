---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- `skills-site` の `ai-chat-apps` の詳細ページに、壊れたリンクが 5 件ある（`SKILL.md` の中の `chatgpt.md` などへの相対リンクが 404）。`site-review map` で見つけた。直していない。
- `workflow/agentflow` のテストは、Windows では 13 件失敗する。どれも元からで、期待する値のパスの区切り（`/` と `\`）の違いによる。直していない。
- AI の利用上限・過負荷での待ち方（待つ秒数、やり直す回数、解ける時刻の扱い）が、`workflow/site-review/site_review/ai.py` と `maintenance/auto-refactor/auto_refactor/agents.py` でほぼ同じ形になっている。agentflow の共通層へ移す候補。
- 台帳に、同じ問題が別の番号で残る。画面の種類が違うもの（どの画面にもある「?」や右上の丸いボタンなど）は同じ指摘と認めない決まりのためと、`checker` が前の指摘どうしの重複をあまり挙げないため。新しい指摘と続いている指摘の件数は、そのぶん多く出る。種類をまたいで 1 件にするかは、ユーザーと決める。

## 完了記録

（最後のステップで書く）
