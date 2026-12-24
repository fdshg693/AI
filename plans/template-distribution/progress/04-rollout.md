# Step 4 の検証結果（2026-12-23）

- 空の git リポジトリに plans・threads・repo-plans・knowledge-vault を README の手順で導入した。4 件とも `up-to-date` になり、lint のエラーは 0。
  - knowledge-vault の `validate.py --strict` は、サンプルの `next_due`（2026-10-25）が過ぎている警告 1 件で終了コード 1 になる。手順どおりサンプルを消せば出ない。
- 手動コピーした `plans/` を `threads/planning/` へ移して threads を導入する手順: 衝突なしで 2 件とも `up-to-date`。threads の手動コピーは、skill-tools で導入した結果と一致した。
- `--local`: 消したファイル（plans の `guides/claude-code-execution.md`）と、直した CLI（knowledge-vault の `compact.py`）で動いた。
- templates の `check_readmes.py`・`check_template_versions.py`・`check_starters.py`: エラー 0。`core/tests`: 25 件成功。
- アンブレラの `plans/`: 衝突は Step 3 で予告された 6 件。差分は整形の違いと、`plan-writing.md` に届いていなかった core の追記だけだったので、`--theirs-all` でそろえた。
- `lint_plans.py plans`: そろえる前も後も 7 プランでエラー 0。
- ruff の `force-exclude`: 全リポジトリの追跡中の `.py` を渡して比べ、対象から外れるのは `plans/` の 2 ファイルだけだった。
- `real_hooks.py` の、書き換えた 2 ケース（`cross_from_umbrella`・`concurrent`）: 成功。
- 整形フックを通すコミットのステージ後も、`skill-tools status` の `plans` は `up-to-date`。
