# Step 1 実装メモ

## 実装メモ

- 判定の文面は `build.py` の `COPILOT_GUARD`。`import os as _copilot_guard_os` を判定の中に閉じ、`render_complete(..., copilot_guard=...)` を `build_all` と `build_entry` の両方が `_needs_copilot_guard(entry)`（`entry.key[0] == "claude"`）で渡す。
- 判定のテストは新規 `tests/claude_hooks/test_copilot_guard.py`。全 16 本を `COPILOT_CLI=1`（`CLAUDECODE` なし、`HOOK_LOG=true`）で流し、無出力・exit 0・プロジェクト配下にファイルが増えないこと。`long_run_collector` で `CLAUDECODE=1` 併用・`COPILOT_CLI` なしは従来どおり動き、`CLAUDECODE=""` は未設定扱い。
- `test_builder.py` に、`claude:*` だけに判定があること（`kilo:stop_alert` は無い）、`recommend_skills` で判定が `import yaml` より前、`build_entry` と `build_all` の結果が一致、`os` を import しない `claude:demo` でも判定が効くこと、を足した。

## `CLAUDECODE` がフックに渡るかの確認

プランの `agent-sessions` レジストリの代わりに、より直接に確かめた。スクラッチの使い捨てプロジェクトに `SessionStart`・`UserPromptSubmit` で `env | grep -E '^(CLAUDECODE|COPILOT_CLI)='` を書き出すフックを置き、`env -u CLAUDECODE COPILOT_CLI=1 claude -p "Reply with just OK" --model haiku` を流した。どちらのイベントでも `COPILOT_CLI=1` と `CLAUDECODE=1` が両方渡った。Copilot のシェルから起動した Claude Code のフックは判定で止まらない。

## 完了記録

- 完了範囲: Step 1 の全部。`agent-compat` で `9d50b10 feat(hooks): skip generated Claude hooks under GitHub Copilot CLI`（`build.py`・テスト・再生成）と `7a4a91f docs(hooks): document the Copilot CLI guard in generated Claude hooks`（`hooks/AGENTS.md`・`generated/README.md`・`docs/differences/copilot.md`）。アンブレラで `just hooks-update` と `just sub-agent-hooks-update`（`templates` 等の `.claude/hooks/` を更新）。
- 検証:
  - `just --justfile agent-compat/hooks/agent-tooling/justfile test` — 564 passed, 2 skipped。外側の環境を `COPILOT_CLI=1`（`CLAUDECODE` なし）にしても、`COPILOT_CLI=1 CLAUDECODE=1` にしても同じ結果。
  - `generate-check` 成功。`ruff check` 成功。
  - 実機の Claude Code でフックに `CLAUDECODE=1` が渡ることを確認（上の節）。
- 計画との差分: 判定テストを新規ファイルに置いたことと、`CLAUDECODE` の確認方法（上の節）だけ。実装の中身は差分なし。
- 残り: 実機の Copilot では、`command` + `args` 形式の `args` が捨てられるので判定まで届かない（プランどおり許容）。他のプロジェクトへ配ったフックはそこで `hooks update` するまで古いまま。ラフプランの 2・3 は未着手のため、プランフォルダは削除せず残す。
