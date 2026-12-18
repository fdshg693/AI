# 完了記録

Step 1〜8 と 99 をすべて終えた（2026-12-18）。

## `just analyze` の前後

| カテゴリ         | 開始時 | 完了時 |
| ---------------- | -----: | -----: |
| complexity       |    943 |    899 |
| intentional-copy |    244 |    302 |
| unused           |    133 |      0 |
| duplication      |    100 |      6 |
| bug-risk         |     89 |      7 |
| simplification   |     83 |      6 |
| performance      |     55 |      0 |
| dependency       |     13 |      0 |
| lint             |      2 |      0 |

- duplication の 100 → 6 のうち 58 件は、直したのではなく `intentional-copy` に分類を変えたもの。
- 残した bug-risk 7・simplification 6・duplication 6 の理由は `maintenance/docs/static-analysis.md` の「誤検知の扱い」に移した。

## 結論の移し先

| 内容                                         | 場所                                                  |
| -------------------------------------------- | ----------------------------------------------------- |
| Claude と Codex の比較                       | `workflow/agentflow/dogfood/model-comparison.md`      |
| 目標文の型・1 実行の上限・比較の検査の作り方 | agentflow-dogfood スキルの `references/task-ideas.md` |
| まとめて直す流し方                           | finding-refactor-targets スキルの手順 4               |
| agentflow 自身の改善                         | `workflow/agentflow/dogfood/backlog.md`               |

## 持ち越しの行き先

| 持ち越し                                         | 扱い                                                                                         |
| ------------------------------------------------ | -------------------------------------------------------------------------------------------- |
| SIM115 6 件・B023 7 件                           | 残す。理由を static-analysis に書いた                                                        |
| 複数パッケージの検証・解析用の設定で流し直す手順 | agentflow-dogfood スキルに足した                                                             |
| `test_quiz_gate.py` の不安定なテスト             | 直した。パスワードを、urlsafe の base64 に現れない空白を含むものにした                       |
| knip collector の `DYNAMIC_EXPORTS`              | 対象が無いので、レポートの「要確認」の表示ごと消した                                         |
| `run()` の引数の dataclass 化                    | backlog に足した                                                                             |
| `_state_diffs`・`_iterate` の分割                | backlog に足した                                                                             |
| 比較の検査の作り方                               | task-ideas.md に足した                                                                       |
| パッケージをまたぐ重複                           | 今はまとめない。必要になったときにユーザーと決める（static-analysis に書いてある方針のまま） |
| aim2 の `typecheck`                              | 直していない。依存の更新なので、このプランとは別に扱う                                       |

aim2 の原因: `ai` 7.0.93 は `@ai-sdk/provider` 4.0.10 を使うが、`@openrouter/ai-sdk-provider` 3.0.0 は `@ai-sdk/provider` を依存に書いておらず、型が別の版（4.0.39）に解決される。

## 検証

- `mcps/dynamic_prompt` の pytest 274 passed、`maintenance/scripts` の pytest 215 passed・1 skipped（消した仕組みのテスト 1 件が減った）。
- `just analyze` は変更後も同じ件数で、collector の失敗は無い。
- dogfood の worktree・ブランチは、アンブレラと 9 つのサブモジュールのどれにも残っていない。

## 計画との差分

- 比較はトークンの合計ではなく、新規の入力・キャッシュの読み取り・出力に分けた。
- 持ち越しの小さい修正 2 件を足した。
