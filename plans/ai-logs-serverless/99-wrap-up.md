---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [ ] Codex は、受け口に届かないと再送せず、その分のログが失われる（Step 1）
- [ ] Codex の `tool_result` は、出力の本文を送らない設定にした。実行したコマンドの引数は送られる（Step 4）
- [ ] VS Code 拡張のログは `terminal_type` が `non-interactive` になり、`vscode` では引けない（Step 4）
- [ ] `just verify-ingest` を実行するたびに、合成ログが S3 に 1 件残る（Step 2）
- [ ] `mac` の普段使いでの確認は約 17 時間で、丸 1 日ではない（Step 4）
- [ ] Windows で `just env-install` を既定（`all`）のまま実行すると、WSL 側の、同期している `settings.json` にも書く。`windows` か `managed` を指定する（Step 5、`lenovo-wsl` の返信）
- [ ] `lenovo-wsl` の `skill-tools doctor` では、`doctor.profile: owner` が無いので ai-logs の 2 項目が検査されない（Step 5、同上）

## 完了記録

（最後のステップで書く）
