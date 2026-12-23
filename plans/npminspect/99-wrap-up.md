---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] `--diff` と `--symbol` の見落とし（Step 6） → このプランで対応: [Step 8](08-diff-and-symbol-gaps.md)
- [x] `--diff` は実装だけの変化を示さない。Files の `Changed` から調べる（Step 8） → ルールに追記: `tools/npminspect/README.md` とスキル `inspecting-npm-packages`
- [x] `--import` は、公開から 7 日未満の依存を固定している版（`ai` の latest など）では失敗する（Step 7） → ルールに追記: 同じ README とスキル
- [x] `--import` の成功した結果は `--refresh` でも取り直さない。`imports.json` を消すと取り直す（Step 7） → ルールに追記: 同じ README
- [x] `--import` を確かめたのは Windows だけで、Linux・macOS での子プロセスの停止は未確認（Step 7） → 報告のみ。Linux は、push 後に CI（ubuntu）の `importer.test.ts` で確かめられる。macOS の CI は無い

## 完了記録

- **完了範囲**: CLI `npminspect`（取得・索引・`--symbol`・`--diff`・`--import`）、使い方スキル `inspecting-npm-packages`、`registry/` の登録、CI のジョブ、既存スキルとの境界。
- **検証結果**: 2026-12-24 に Windows で、テスト 200 件と型チェックが通った。実際のパッケージでの確認は各ステップに書いた。CI のジョブは、push していないのでまだ動いていない。
- **計画との差分**: Step 6 の検証を受けて Step 8 を足し、Step 7 より先に行った。ほかは各ステップの「計画との差分」「実行中に判明した変更」。
