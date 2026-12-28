---
type: Plan
status: planning-breakdown
steps:
  upstream-docs-sync-windows-tests: todo
  dogfood-powershell-deny: todo
  wrap-up: todo
---

# maintenance の Windows での不具合の修正 実装プラン

移動元: アンブレラの `plans/windows-tests-and-vault-sample.md`（`6a9a128` まで）を分割したもの

`maintenance/` のコードのうち、Windows でだけ起きる以前からの問題を直す。作業のステップは独立していて、どちらから始めてもよい。

## やること

- **upstream-docs-sync-windows-tests**: `maintenance/scripts/tests/test_upstream_docs_sync.py` のうち、Windows で失敗する 7 件を直す。期待値のパス区切りが `/` になっている（2026-12-24 に確認）。
- **dogfood-powershell-deny**: `run_dogfood.py` の拒否リストが、Windows の `PowerShell` ツールでも効くようにする（2026-12-26 に追加）。
  - `EXTERNAL_WRITE_DENY` は `Bash(...)` だけなので、同じ項目を `PowerShell(...)` でも拒否する。今は `PowerShell(...)` を広く許可すると、`git push` などを止められない可能性がある。
  - `PowerShell(claude:*)`（既定）と、`--allow-nested-claude` のときの `PowerShell(claude *dangerously-skip-permissions*)`・`PowerShell(claude *bypassPermissions*)` が実際に拒否することを確かめる。`Bash` の同じ書き方は macOS（Claude Code 2.1.354）で確認済み。

## 読むべきファイル・実行推奨Grep

**拒否リストの組み立てを確かめるため（優先度: 高）**

- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py` — `EXTERNAL_WRITE_DENY`・`NESTED_CLAUDE_DENY` と、`--disallowedTools` に渡す所

## 触るファイル

- 変更: `maintenance/scripts/tests/test_upstream_docs_sync.py` — パス区切りに左右されない比べ方
- 変更: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py`・`maintenance/scripts/tests/test_run_dogfood.py` — `PowerShell` の拒否

## 決定事項・注意点

- `PowerShell(...)` の拒否は、文字列を足すだけでなく、Windows で実際に拒否されることまで確かめる。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。Windows の端末で行う（mac では失敗を再現できない）。
- 着手する前に、[plan-writing.md](guides/plan-writing.md) のプランレビューを 1 回受けて `ready` にする。
- 検証: Windows で `test_upstream_docs_sync.py` と `test_run_dogfood.py` が全件通る。

## 報告事項

## 完了記録
