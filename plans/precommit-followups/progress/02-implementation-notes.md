# Step 2 実装メモ

> [../02-uv-lock-ownership.md](../02-uv-lock-ownership.md) の実行記録。後続への作業指示は各ステップのプラン本文が正本。

## 検証（2026-12-20）

- Windows のハーネス: 全 27 ケースを流した。既存の 23 ケースに NG は無く、`umbrella uv.lock rewritten` の注記が消えた。版上げで `uv.lock` が古いままでも、後段の `uv run --frozen`（format・check）は通る。残る注記は 04 の `local-configs-check` だけ
- 足した 4 ケースは、最初の通しでは `pointer_uv_lock` の後の 3 つがハーネス側の問題（前のケースが残した `touch.py` と同じ内容で差分が出ない）で NG。直して該当ケースを流し直し、すべて通過
- WSL: `test_precommit_boundary.py`・`test_sync_uv_lock.py`・`test_precommit_main.py` の 33 件が通過
- Windows の pytest: `maintenance/scripts/tests` で落ちるのは、境界テストと `test_build_skill_tools_help.py`（1 件）・`test_skills_plugin_index.py`（1 件）・`test_skills_plugin_index_hook.py`（4 件）。既存分は変更前の `4dbea5b` でも同じ理由（子プロセスの出力の文字コード）で落ちる。後の 3 ファイルは WSL では全件通過
- 未確認: macOS、ネットワーク不通での `uv lock` の失敗（単体テストで模擬しただけ）

## 実装中の判断

- `uv lock --check` が通っても、`uv.lock` が未ステージなら（手の `uv run` の跡）ステージする。`uv lock` が要るかどうかとは別に判定する
- `lock` フェーズは自分でも preflight を流す。`just precommit-lock` を手で流したときも同じ条件で止まる
- 起動条件の glob は `lefthook.yml` では固定の一覧になる。`pyproject.toml` の members とのずれは `test_sync_uv_lock.py` が検出する
- ハーネスの上書きは、パッチをテキストで渡すと Windows で CRLF になって当たらなかったので、バイト列で渡す形に直した
