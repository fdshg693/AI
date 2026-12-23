---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [x] 決めた範囲と基準（段階 C、6 か月前、待機期間 7 日、脆弱性の期限など） → ルールに追記: `maintenance/docs/dependency-policy.md`
- [x] 使わないと決めた・試さなかったもの（`actions.lock`、Dependabot の更新 PR、Static Web Apps の `node:24`） → 別のプランへ: [dependency-policy](../dependency-policy/00-overview.md)
- [x] 版の指定が無い単体スクリプトの依存が 29 個ある（Step 1） → ルールに追記: `maintenance/docs/dependency-policy.md`（中身を触るときに範囲を書く）
- [x] `aim2`・`admin-web`・`infra/` などのテストは CI で動いていない（Step 1） → 対応しない（後続プランの対象外と決めた。CI に足したものから月次の対象に移す）

## 完了記録

- **完了した範囲（2026-12-22）**: Step 1〜3。棚卸し、更新の仕組みの調査、範囲の決定。決定は [03-proposal.md](03-proposal.md) の「決定内容」にある。
- **検証**: `lint_plans.py` でプランの整合を確認した。依存・設定・CI は変更していない。
- **計画との差分**: 範囲の案に、初版に無かった「0.x のマイナーはメジャーと同じ扱い」「テストの無いものは段階 A」を足した。GitHub Actions の固定方法は決めずに後続へ回した。
- **後続**: 整備と試験的な適用は [dependency-policy](../dependency-policy/00-overview.md) で行っている。要る知見は 2026-12-24 に書き写した。
