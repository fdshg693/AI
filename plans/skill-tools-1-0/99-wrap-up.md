---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [ ] 説明が英語だけのスキルは、日本語の質問（「スキルの作り方」「サブエージェントの作り方」など）で上位に出にくい。`meta.description`（日本語）を語彙検索の対象に足すと改善する見込みだが、試していない（Step 1）
- [ ] `tests/test_github_archive.py` のテスト名に gzip の時刻が入るため、`pytest -n` が「収集したテストが違う」で止まることがある。`PYTHONHASHSEED` を固定しないときも同じ（Step 1）

## 完了記録
