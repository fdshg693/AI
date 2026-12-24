---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [ ] 概要の「主要な決定事項」の ★（ユーザーの確認がまだ）に、確認が取れた記録が無い。そのまま適用済み（全体）
- [ ] Python の初回のまとめ更新は、次の月次で行う。`uv.lock` に脆弱性のある依存が 7 件残っている（Step 7、[issue #29](https://github.com/fdshg693/AI/issues/29)）
- [ ] `web-lookup` のロックに、脆弱性のある依存が 8 件残っている。今回の対象外（Step 7）
- [ ] Windows では、以前から 28 件のテストが失敗する（`agentflow` 19、`automation` 4、`skill-tools` 2、`agent-tooling` 2、`issue-to-pr` 1）。Linux の CI では起きない（Step 2〜4）
- [ ] Terraform 1.17.3 の `plan` は 3 ルートだけで行った。残り 5 ルートは `validate` まで（Step 1）
- [ ] `memo` の `switch_user` は、無認証の HTTP と新しいプロトコルの組み合わせでは、切り替わってもユーザー管理ツールが隠れたままになる（Step 2）
- [ ] `gdevdocs` は API キーが要るので、`fastmcp` 4 での実際の接続を確かめていない（Step 2）
- [ ] `skills-site` のスキル提案の応答は 4〜23 秒とばらつく（Step 1）
- [ ] `@secretlint/secretlint-rule-preset-recommend` は非推奨。secretlint 14 へ上げるときに消す（Step 7）
- [ ] 2026-12-22 の `admin-web` のデプロイ後、サインイン後の画面は見ていない（Step 8）
- [ ] `task cloud:admin:check` は macOS・Linux で動かしていない（Step 8）
- [ ] ほかの端末では、`docker build -t claude-docker:local workflow/claude-docker` のやり直しが要る（Step 8）

## 完了記録

（最後のステップで書く）
