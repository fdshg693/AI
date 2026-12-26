---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [x] Codex は、受け口に届かないと再送せず、その分のログが失われる（Step 1） → 文書化済み: `infra/ai-logs/README.md`
- [x] Codex の `tool_result` は、出力の本文を送らない設定にした。実行したコマンドの引数は送られる（Step 4） → 文書化済み: `docs/client-setup.md`・`docs/telemetry-data.md`
- [x] VS Code 拡張のログは `terminal_type` が `non-interactive` になり、`vscode` では引けない（Step 4） → 文書化済み: `docs/client-setup.md`
- [x] `just verify-ingest` を実行するたびに、合成ログが S3 に 1 件残る（Step 2） → 文書化済み: `infra/ai-logs/justfile`
- [x] `mac` の普段使いでの確認は約 17 時間で、丸 1 日ではない（Step 4） → 報告のみ
- [x] Windows で `just env-install` を既定（`all`）のまま実行すると、WSL 側の、同期している `settings.json` にも書く。`windows` か `managed` を指定する（Step 5、`lenovo-wsl` の返信） → 報告のみ（既定の書き込み先と `managed` の使い方は `docs/client-setup.md` にある）
- [x] `lenovo-wsl` の `skill-tools doctor` では、`doctor.profile: owner` が無いので ai-logs の 2 項目が検査されない（Step 5、同上） → 文書化済み: `docs/integrations/device-setup.md`（`doctor.profile: owner` の設定）
- [x] `lenovo-wsl` の `.env` の旧キーと、`lenovo-windows`・`lenovo-wsl` の `.ai-logs.bak` が残っている可能性がある（Step 5） → 報告のみ（ユーザーが各端末で消す）

## 完了記録

- **完了範囲**: 受け口（Lambda・S3）、読む側のコマンド、3 端末の切り替え、過去ログの移設、VM と Azure の廃止、コードと文書の片付け。
- **検証結果**: 3 端末のログが S3 に届くこと、過去ログ 155 日・130,438 行の全日付の照合を確認済み（Step 5）。終了時の再検証はしていない。
- **計画との差分**: VM に丸 1 日届かないことの確認は省略した。他端末の不要ファイルの一部は、削除を確かめずに終えた。
