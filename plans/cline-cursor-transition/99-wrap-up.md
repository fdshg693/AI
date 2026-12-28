---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] 旧 CLI（`agent`・`cursor-agent`）の終了日は、公式文書に見つからない。`cursor-*` の CLI の部分を消す時期が決められない（プラン作成時） → `cursor-cli-docs` スキルに「見つからない」と記載済み。月ごとの `upstream-docs-sync` で公式文書の変化を見る
- [x] Step 1 で README を移すと、`agents-rules` の `targets.py` のコメントの参照が切れる（プラン作成時） → このプランで対応: Step 4
- [x] `grok` への対応は足さなかった。使うことにしたときに要る調査結果は、[02-research-grok-cli.md](02-research-grok-cli.md) と `progress/02-grok-cli.md` にある。プランを消す前に、残すかを決める（Step 3） → 後続のプランは作らない。要るときは git の履歴（`git show 945fa86:plans/cline-cursor-transition/progress/02-grok-cli.md`）から読む
- [x] 旧 CLI の自動の切り替えを止めたのは、この Mac だけ。ほかの Mac・Linux で `agent` を対話で起動すると、切り替わるおそれがある（Step 3） → `agent-mailbox-usability-rollout` の `other-devices`
- [x] `grok` のフックに `GROK_HOOK_EVENT` が届くことは、文書だけで確かめた。実機では未確認（Step 3） → `hook-distribution.md` に「実機では未確認」と記載済み。`grok` を使うまで確かめない
- [x] `grok` の判定が入ったフックは、この Mac の 5 か所にだけ入れ直した（2026-12-28）。ほかの端末でも入れ直しが要る。`agent-mailbox-usability-rollout` の `other-devices` と一緒に行える（`grok-hook-guard`） → `agent-mailbox-usability-rollout` の `other-devices` に書き写した
- [x] `cursor-cli-use` の `README.md` のモデルの説明は、2026-07 の Grok 4.5 のまま。`SKILL.md` の表は Grok 4.7（`cursor-docs-grok-build`） → このプランで対応: README を Grok 4.7 に直した
- [x] `cursor-cli-use` に足した `agent --version` の確認を、`grok` に切り替わった端末では試していない（`cursor-docs-grok-build`） → 後続なし。`grok` に切り替えた端末が無い。外れても、版を見て判断する一文だけなので害は小さい

## 完了記録

- 2026-12-28 完了。
  - Cursor 向けのスキル・設定・文書を、Agents Window と旧 CLI の説明に直した。
  - `grok` への対策は 2 つ: `.cursor/rules/` に `.md` を置かないことと、Claude Code 用のフックを `grok` では何もせずに終わらせること。どちらも `grok` の実機では動きを確かめていない。
  - `grok` を対応ツールには足していない。旧 Cursor プランとモデルの選び方は変えていない。
