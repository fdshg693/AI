# Step 3 の検証結果（2026-12-23）

- skill-tools のテスト: 986 件成功、2 件失敗、2 件 skip。失敗は [Step 2 の記録](02-catalog-and-search.md) にある既存の問題だけ。
- プランの検証項目は、次のテストで確かめた（一時プロジェクトで CLI を実行する）。
  - プランのフォルダと「導入先固有の運用」の書き足しがあっても衝突なしで更新される: `test_update_takes_everything_and_keeps_what_is_the_projects`
  - 1 ファイルだけの衝突、`--theirs`、`--ours` のあとの再通知: `test_a_conflict_leaves_one_file_and_takes_the_rest`
  - 中断からの復旧: `test_an_interrupted_install_is_rolled_back_by_the_next_command`
  - `.skill-tools/` の無い CRLF の複製で同じ状態になる、lock だけのプロジェクトが `status --all-projects` に出て `prune` で消えない: `test_a_clone_without_local_state_is_judged_the_same`
  - local と GitHub（fake）のどちらの source でも lock が書き換わらない: `test_github_source_installs_the_same_files`
- 実リポジトリの source で、空の git リポジトリに threads（plans を含む）・knowledge-vault・spoken-script を導入した。4 件とも `up-to-date` になり、ルートで重なる `AGENTS.md`・`README.md` は先に入れたものが残った。`threads/planning/lint_plans.py` も動いた。
- アンブレラのルートで `templates install plans --dry-run` を実行した（書き込みなし）。Step 4 で衝突として出るのは次の 6 件: `AGENTS.md`・`guides/claude-code-execution.md`・`guides/plan-writing.md`・`guides/rough-plan.md`・`lint_plans.py`・`snapshot_plan.py`。
- 実際の GitHub API を使った導入は試していない（fake だけ）。
