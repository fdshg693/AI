# 完了記録

## 完了した範囲

Step1〜6 すべて。Step6 では、スキル `wrapper-dogfood` の手順で `todo_runner` × haiku を実 API で 2 回動かした（2026-12-02、合計 $0.30）。

| run_id                            | ネタ                                      | 反復 / stop_reason | コスト  | 検証        | 結果                    |
| --------------------------------- | ----------------------------------------- | ------------------ | ------- | ----------- | ----------------------- |
| 20261202T142934Z-todo_runner-af0b | automation の README と cli.py の食い違い | 1 / all_done       | $0.0906 | pass        | 差分 0（食い違いなし）  |
| 20261202T143146Z-todo_runner-0acd | run_id が 0 件のときの候補（runs.py）     | 2 / all_done       | $0.2065 | pass / pass | 整えて `mac` に取り込み |

findings は `wrapper/dogfood/findings/<run_id>.md`。

## 検証結果

- 記録（`runs.py show`・`--iteration N`・`agent-logs show`）、反復ごとのコミットとトレーラ、検証、`dogfood.py cleanup` は手順どおりに動いた。サイクルを止める欠陥（記録が取れない・コミットが壊れる）は無かった
- 取り込んだ成果物は `uv run pytest workflow/wrapper/test_runs.py` で 11 passed、ruff format / check も通過

## 計画との差分

- 2 回目のネタを 0 件の場合だけに絞った（複数件はすでに候補を出していた）
- Step4 の保留した決定（検証の失敗の扱い）は、失敗が 1 度も起きなかったので確定せず backlog に移した
- 主な findings（backlog の上位に反映）: `--verify` の存在をプロンプトで伝えていないため、シェルの無いエージェントが「テストが通ることを確認」タスクを作り、読んだだけで done にする／「1 反復 1 タスク」の指示が 2 回とも守られない／prepare で止まった理由が記録に無い／コミットの件名が長すぎる
- スキルの `references/task-ideas.md` に、確認だけで終わりうるネタを避けることと、目標に「テストが通ること」と書くときの注意を足した
