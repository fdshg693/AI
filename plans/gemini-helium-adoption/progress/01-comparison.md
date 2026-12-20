# Step 1 の比較の記録（2026-12-20）

表と読み取れることの正本は [model-comparison.md](../../../workflow/agentflow/dogfood/model-comparison.md) の「不具合の修正と関数の整理での helium と hydrogen の比較」。ここには、判定の根拠と確かめ方だけを残す。

## 採用の条件との照合

| 条件                                         | helium low                            | helium medium          |
| -------------------------------------------- | ------------------------------------- | ---------------------- |
| 最後の検証と採点用テストに通る               | 満たす（14 件・19 件）                | 満たす（14 件・19 件） |
| 認知的複雑度がどれも 15 以下                 | 外す（17）                            | 満たす（14）           |
| 手直しが同じ effort の hydrogen より多くない | 満たす（hydrogen low は条件を外した） | 満たす（どちらも無し） |

helium の `medium` の差分には、解析用の ruff の PLR0913 が 1 件ある（`_record_failure` の引数が 6 個。上限 5）。hydrogen の `medium` には無い。条件に入れていない指摘なので手直しに数えなかった。数えると 3 つ目の条件は外れる。

## 確かめ方

- `minimal_agent`: effort なしの `gemini-helium` と `options.agy.effort = "low"` で成功。`agent.jsonl` の `model` は `gemini-helium`（5 ステップ・60,639 トークン）。`actions_report.py` の指摘は 1 件で、題材にした `PENDING`・`EXPECTED` の誤分類だった。
- 採点用テスト: 直す前のコードでは `PENDING`・`EXPECTED` の 2 件だけが落ち、17 件は通る。
- 動作の差: `conclusion`・`status`・`state`・URL の組み合わせ 1,260 通りと、2〜3 件の並び 1,872 通りで、元のコードと結果を比べた。
- 比較用の `config.toml` は控えに戻した（`cmp` で一致）。
- 目標文・採点用テスト・比較のスクリプトは `temp/helium-trial/`（gitignore 済み）。

## 検査の修正

`check_model_refs.py` のテスト 28 件が成功。コミット 586c261。
