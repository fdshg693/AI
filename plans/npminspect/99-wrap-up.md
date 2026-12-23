---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- Step 6 の検証で見つかった `--diff` と `--symbol` の見落としは、[Step 8](08-diff-and-symbol-gaps.md) で直した。`--diff` は実装だけの変化を示さない（Files の `Changed` から調べる）。
- `--import` は、公開から 7 日未満の依存を固定している版（`ai` の latest など）では失敗する。成功した結果は `--refresh` でも取り直さず、`imports.json` を消すと取り直す。確かめたのは Windows だけで、Linux・macOS での子プロセスの停止は未確認。

## 完了記録
