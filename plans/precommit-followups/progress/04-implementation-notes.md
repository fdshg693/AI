# Step 4 実装メモ

> [../04-local-configs-deinit.md](../04-local-configs-deinit.md) の実行記録。後続への作業指示は各ステップのプラン本文が正本。

## 検証（2026-12-20）

- Windows のハーネス: 全ケースが `all ok` で、注記は 0 件。`not_checked_out`（`site` を deinit して `tools` をコミット）は 1 回で通り、`check_local_configs: skipped` の行が出る
- WSL: `test_check_local_configs.py`・`test_repo_git.py`・`test_check_device_setup.py`・`test_precommit_main.py` と、Windows で落ちる 4 ファイルの計 105 件が通過
- Windows の pytest: `maintenance/scripts/tests` は 299 件通過、27 件失敗。失敗は 02・03 と同じ 4 ファイルだけで、原因も同じ（子プロセスの出力の文字コード）
- 全サブモジュールを checkout した状態の `local-configs-check` は、違反なし・飛ばした行なし
- 未確認: macOS
