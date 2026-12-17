# Step 8 実装メモ（2026-12-17）

## 着手時の状態

- `just models-check`（`--warn-only` なし）は退役 0 件・未登録 0 件・警告 0 件で exit 0。
- precommit-followups は全ステップ未着手で、`precommit/__main__.py` の競合なし。

## コミット

| コミット                                                             | 内容                                                                                                                                                                                                                                                                                     |
| -------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `feat(repo): retire the old model generations replaced in steps 3-6` | `retired` に `gpt-5.6-sol`・`gpt-5.6-terra`・`gpt-5-mini`・`gpt-5-nano`・`gpt-4*`・`claude-3*`・`claude-opus-4*`・`claude-sonnet-4*`・`claude-haiku-4*`・`gemini-2.5-*`・`z-ai/glm-5.3-flash`・`minimax/minimax-m3`・`cline-pass/glm-5.2`・`cline-pass/minimax-m3`・`cline-pass/kimi-k3` |
| `feat(maintenance): block retired model IDs in pre-commit`           | `CHECK_TASKS` に `model-refs-check`（`("**",)`、`--staged`、`umbrella_only` なし）。`Task.args` を足して `call="list"` で渡す。テスト 1 本、lefthook-automation・model-selection・scripts/AGENTS.md                                                                                      |
| `ci(repo): fail umbrella-check on retired model IDs`                 | `umbrella-check.yml` の `--warn-only` とコメントを削除。`check_model_refs.py` の docstring                                                                                                                                                                                               |

## 検証

- `allow` を外して数えると、新旧の退役パターンに当たる出現は 362 件。すべて `allow`（`plans/**`・テスト・`ids` 付きの記録）で、`allow` ありでは 0 件。
- `tests/test_precommit_main.py`・`test_precommit_boundary.py`・`test_check_model_refs.py`・`test_model_refresh_report.py` が通る。
- `gpt-4o` を書いたファイルをアンブレラでステージして `precommit check` を流すと `model-refs-check` が FAILED(1) で止まる（確認後に削除）。
- `--warn-only` を外す直前に全サブモジュールを fetch し、`origin/main` に未取り込みのコミットが無いこと、全走査が 0 件であることを確かめた。

## 計画との差分

- 退役候補に `gpt-4*`・`claude-opus-4*` を足した（どちらも置き換え対象の出現は無く、記録だけ）。
- `call="args"` ではなく既存の `call="list"` に `args` を渡す形にした。

## 完了記録

Step 8 は完了。差分は上の「計画との差分」の 2 点。プラン全体は Step 7 の pwdo の実測が残るため未完了。
