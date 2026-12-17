---
type: Plan Step
status: implementing-done
---

# Step 5: 古いモデルで取った dogfood findings の選別と削除

## やること

`workflow/agentflow/dogfood/findings/` の 4 件を 1 件ずつ読み、削除するか残すかを決める。削除したものは `backlog.md` の「済」からのリンクを外す（済の項目自体はコミットへの言及で根拠を残す）。残すものには、使ったモデルの実 ID が古い世代・低い役割であることを注記する。

現状（プラン作成時点）:

| findings                               | モデル                             |
| -------------------------------------- | ---------------------------------- |
| `20261202T142934Z-todo_runner-af0b.md` | haiku（claude-haiku-4-5-20251001） |
| `20261202T143146Z-todo_runner-0acd.md` | haiku（claude-haiku-4-5-20251001） |
| `20261203T120918Z-todo_runner-8472.md` | haiku（claude-haiku-5-5）          |
| `20261203T121428Z-todo_runner-831f.md` | haiku（claude-haiku-5-5）          |

## 実行中に判明した変更

- ユーザー判断で 4 件とも削除した（既定が sonnet＝daily になり、haiku＝simple で取った結論は世代を問わず参考にならない）。backlog の「済」はコミット名に付け替え、モデル依存の観測（1 反復で複数 done、検証失敗が起きない、`--verify` の効果）は「sonnet での再測定待ち」にした
- スキルの `references/task-ideas.md` にも 0acd へのリンクがあったので外した（SKILL.md の `meta.version` を 1.0.5 に）。workflow コミット a8e0043

## 読むべきファイル

- 対象: `workflow/agentflow/dogfood/findings/*.md`、`workflow/agentflow/dogfood/backlog.md`、`workflow/agentflow/dogfood/README.md`
- 判断基準の元: `workflow/.claude/skills/agentflow-dogfood/SKILL.md`（「推測で haiku が弱いで済ませない」など、findings が何を書くべきか）

## 触るファイル

- 削除 `workflow/agentflow/dogfood/findings/<該当>.md`
- 変更 `workflow/agentflow/dogfood/backlog.md` — リンクの付け替え、モデル依存の結論から出た未着手ネタの見直し
- 変更（残すもの）`workflow/agentflow/dogfood/findings/<残す>.md` — 注記
- 変更（必要なら）`workflow/agentflow/dogfood/README.md` — findings を読むときは実 ID と SSOT の版を見る旨

## 決定事項・注意点／落とし穴

- 削除の基準: 結論や「原因」の推測がモデルの能力（例: af0b の「haiku は残りもすぐ終わると判断して続けた」）に依存し、現行の推奨モデルでは再現するか分からないもの。ワークフローの仕組みの事実（stop.json が無かった、run_id の案内が無かった等）だけで、対応がすでに「済」のものは残してよい。
- 全件削除になってもよい（ユーザーの指示どおり、ミスリードなら消す）。その場合も backlog の「済」はコミット名で辿れるようにしておく。
- 未着手の改善ネタ（backlog「agentflow 自身の改善」）のうち、削除した findings だけを根拠にしているものは、根拠を「再測定待ち」にする。
- 新しいモデルでの dogfood 再実行はこのプランの範囲外（Step4 で既定を直した後、通常のドッグフードとして行う）。

## ルール更新ポイント

- なし（findings に実 ID と SSOT の版を書くルールは Step4 で dogfood スキルに入れる）

## 進め方

- **実行主体**: メイン（4 件と少なく、判断そのものが作業）。削除・残す判断の一覧をユーザーに見せてから消す。
- **TODO化**: 1 TODO・1 コミット（workflow サブモジュール内）→ アンブレラでポインタ更新。
