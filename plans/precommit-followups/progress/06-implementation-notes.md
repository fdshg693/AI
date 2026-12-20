# Step 6 実装メモ

> [../06-real-hooks-harness.md](../06-real-hooks-harness.md) の実行記録。

## 実装中の判断

- `snap()` は `uv.lock` を別のキーで持ち、どのケースでも変わっていないことを確かめる。以前は注記を出すだけだった。ポインタ更新のコミットの後に残る変更も、注記ではなく失敗にした
- 上書きのパッチは `git diff HEAD` で作る。以前の `git diff` では、ステージ済みの変更が写らなかった
- ラッパーのケースは `python -X utf8` でラッパーを起動する。`PYTHONUTF8` と違い、フックの子プロセスには引き継がれない
- `catalog_with_parallel_generate` は、触るファイルを `rglob` の先頭で選んでいた。Windows では `bash.py`、Linux では `rules.py` になり、`rules.py` では `generated/*/scoped_rules.py` が作り直されて未ステージで残る。lefthook の `stage_fixed` がステージ済みのファイルしか足し直さないためで、[lefthook-automation](../../../maintenance/docs/lefthook-automation.md) は残留を追加コミットに入れると決めている。`CATALOG.md` と同じコミットに入れる形への変更は、このプランでは行わない
- Windows で落ちていた pytest は、文字コードを直すと別の原因が出た。境界テストは、フックの `run:` に書いた `python.exe` のパスの `\` を sh が落としていた。`test_skills_plugin_index.py` と `test_skills_plugin_index_hook.py` は、`write_text()` が改行を CRLF にしていた

## 完了記録

- 範囲: ハーネスの移設、Windows 対応、05 のケースの追加、ドキュメント 2 件（`lefthook-automation.md`・`maintenance/scripts/AGENTS.md`）、Windows で落ちていた pytest 4 ファイルの修正
- WSL（Ubuntu、lefthook 2.1.11）: 全 29 ケースを流し、`catalog_with_parallel_generate` だけが上の理由で NG。ケースを直して流し直し、通過。約 6 分
- Windows（lefthook 2.1.9）: 全 29 ケースが通過（WSL と並行で 10 分あまり）。そのあと `--setup` で作り直し、直した `catalog_with_parallel_generate` と `wrapper_dirty_submodule` を流し直して通過
- pytest: 直した 4 ファイルの 43 件が、Windows と WSL の両方で通過
- 計画との差分: ケースの期待値の変更と、判断を保留していた pytest の修正（上のとおり）
- 未確認: macOS（`test_registered_cli_versions.py` の `aim`・`icw` の失敗の再現を含む）、ネットワーク不通での `uv lock` の失敗（単体テストで模擬しただけ）
