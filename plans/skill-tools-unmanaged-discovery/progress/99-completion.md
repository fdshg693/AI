# 完了記録: skill-tools 管理外スキルの検出と取り込み

## 完了記録

- **完了範囲**: Step1 `installed-skills --unmanaged`、Step2 `adopt`（`skill_tools/install/unmanaged.py` の `adopt_targets` / `choose_target` / `execute_adopt`、`cli/skills.py` の `_command_adopt`）。skill-tools は 0.12.0。docs（`commands.md`・`projects.md`・README）、`skill-tools-cli` SKILL.md（1.2.19）、`maintenance/docs/skill-tools-contract.md` を更新した。
- **検証結果**: `uv run pytest tools/skill-tools/tests` 全件成功（`test_adopt.py` 14 件を含む）。`ruff check` / `ruff format --check` 成功。アンブレラで `skill-tools adopt --all --dry-run` は `(no unmanaged skills)`。
- **計画との差分**: [02-adopt.md](../02-adopt.md) の「実行中に判明した変更」に反映済み。要点は、target の逆引き方法と `--target default`、選択子で 1 つでも不可なら全体を止めること、`store-link` は取り込まないこと。

`blocks` の [skill-tools-install-report.md](../../skill-tools-install-report.md) が未完了なので、このプランフォルダの削除は保留する。
