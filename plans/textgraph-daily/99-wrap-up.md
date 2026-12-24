---
type: Plan Step
---

# Step 99: 完了処理

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [ ] 各端末に残る `.textgraph/`（旧索引）は、もう使わない。消してよいが、`.gitignore` の行を外すのは全端末で消した後（Step 1）
- [ ] ほかの端末では、`skill-tools.yaml` の `install_skills` に textgraph を足して `skill-tools skills sync` する（Step 5）
- [ ] `textgraph-git` で入れた旧版は `ignore_targets` を未知のキーとして止まるので、各端末で入れ直す（Step 1）

## 完了記録
