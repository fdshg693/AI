---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

Step 6 のスキル検証（`hono` 4.5.0 → 4.6.0）で見つかった CLI の課題。スキルには回避の手順を書いた。CLI は直していない。

- `--diff` は、公開された宣言が使う非公開の型の変化を拾わず、その入口を `No differences` と書く。`hono/compress` の `CompressionOptions` に `threshold` が増えても出ない。README には `type A = B` の別名の場合だけ制限が書いてある。同じファイルの非公開の型まで比べるか、`No differences` に「`.d.ts` は変わっている」と添える案がある。
- `--symbol` で実装を辿れないとき、stderr は入口の `dist/index.js` を示すが、実装は `dist/context.js` にあることがある（`hono` の `Context`）。型だけで公開されたクラスは、入口の JavaScript から辿れないため。型定義と対になる `.js` を先に示す案がある。

## 完了記録
