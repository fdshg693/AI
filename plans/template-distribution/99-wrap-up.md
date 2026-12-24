---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [ ] 収集 API のデプロイを確かめるまで、`templates install`・`update`・`remove` と、テンプレート宛ての `feedback add` には `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける。付けないと記録が失われる（Step 6）
- [ ] 実際の GitHub API を使ったテンプレートの導入は試していない（Step 3）
- [ ] `core/idea-exploration/tests` は Windows で 4 件エラーになる。`subprocess.run(text=True)` に `encoding` が無いため（Step 1、以前からの問題）
- [ ] skill-tools の `test_tool_entry_uses_the_readme_for_lexical_text_only` と `test_concurrent_appends_keep_every_line` が Windows で失敗する。後者では、並行した追記で `_append_lock` が `PermissionError` になる（Step 2、以前からの問題）
- [ ] knowledge-vault のサンプルは `next_due`（2026-10-25）が過ぎていて、消さずに `validate.py --strict` を実行すると終了コード 1 になる（Step 4）
- [ ] デプロイの確認で送る記録は収集 API に残る。FB は消えない（Step 5）

## 完了記録

（最後のステップで書く）
