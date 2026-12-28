---
type: Plan
status: implementing-in-progress
steps:
  upstream-docs-sync-windows-tests: done
  dogfood-powershell-deny: done
  wrap-up: paused
---

# maintenance の Windows での不具合の修正 実装プラン

移動元: アンブレラの `plans/windows-tests-and-vault-sample.md`（`6a9a128` まで）を分割したもの

`maintenance/` のコードのうち、Windows でだけ起きる以前からの問題を直す。残る作業は `dogfood-powershell-deny` だけ。

## やること

- **upstream-docs-sync-windows-tests**: `maintenance/scripts/tests/test_upstream_docs_sync.py` のうち、Windows で失敗する 7 件を直す。`61f66b8`（2026-12-25）で修正済みで、残りの作業は無い（2026-12-28 に Windows で 12 件すべて成功を確認）。
- **dogfood-powershell-deny**: `run_dogfood.py` の拒否リストが、Windows の `PowerShell` ツールでも効くようにする（2026-12-26 に追加）。
  - `EXTERNAL_WRITE_DENY` は `Bash(...)` だけなので、同じ項目を `PowerShell(...)` でも拒否する。今は `PowerShell(...)` を広く許可すると、`git push` などを止められない（2026-12-28 に実測。30 項目すべてが通った）。
  - PowerShell での再帰削除（`Remove-Item -Recurse` と、その別名・省略形）も拒否する。
  - `PowerShell(claude:*)`（既定）と、`--allow-nested-claude` のときの `PowerShell(claude *dangerously-skip-permissions*)`・`PowerShell(claude *bypassPermissions*)` が実際に拒否することを確かめる。`Bash` の同じ書き方は macOS（Claude Code 2.1.354）で確認済み。

## 読むべきファイル・実行推奨Grep

**拒否リストの組み立てを確かめるため（優先度: 高）**

- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py` — `EXTERNAL_WRITE_DENY`・`NESTED_CLAUDE_DENY` と、`--disallowedTools` に渡す所

## 触るファイル

- 変更: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py`・`maintenance/scripts/tests/test_run_dogfood.py` — `PowerShell` の拒否と、`Bash` との対応を固定するテスト
- 変更: `maintenance/plugin/skills/skill-dogfooding/SKILL.md` — 渡してはいけない広い許可に `PowerShell` の例を足す（`meta.version` も上げる）

## 決定事項・注意点

- `PowerShell(...)` の拒否は、文字列を足すだけでなく、Windows で実際に拒否されることまで確かめる。`dontAsk` では許可漏れでも拒否されるので、`--allow "PowerShell"` を渡し、拒否対象でないコマンドが通ることも同時に見る。コマンドは `--help` など無害なものだけにする。
- `rm -rf` は PowerShell では `Remove-Item` の別名だが、`-rf` という引数は無い。`PowerShell(rm -rf:*)` だけでは `rm -r -fo` や `Remove-Item -Recurse` が通るので、`PowerShell(Remove-Item *-r*)` を足す。別名（`rm`・`ri`・`del`・`rd`・`rmdir`）と大文字・小文字は Claude Code が揃えて照合する。`-r` を名前に含むパスの削除も拒否するが、害は無いので許容する。
- `pwsh -Command` などに包んだコマンドは拒否リストの対象外とみなし（`bash -c` と同じ）、広い許可を渡さないことで防ぐ。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。Windows の端末で行う（mac では失敗を再現できない）。
- プランレビューは 2026-12-28 に 1 回受けて反映済み。
- 検証: Windows で `test_upstream_docs_sync.py` と `test_run_dogfood.py` が全件通る。`run_dogfood.py` の作る `claude` コマンドで、拒否リストの全項目が `PowerShell` ツールで拒否される。

## 報告事項

- [x] `upstream-docs-sync-windows-tests` は、プランに書いた時点より後の `61f66b8` で直っていた → 報告のみ
- [x] `pwsh -Command '...'`・`cmd /c '...'` に包んだコマンドは、PowerShell の拒否リストに掛からない（実測） → このプランで対応（`SKILL.md` で広い許可を禁止）

## 完了記録

- **範囲**: `dogfood-powershell-deny` を `46a4525` で実装した。`upstream-docs-sync-windows-tests` は `61f66b8` で修正済みだった。
- **検証**（Windows、Claude Code 2.1.354、2026-12-28）: `test_upstream_docs_sync.py` 12 件と `test_run_dogfood.py` 59 件がすべて成功。`--allow "PowerShell"` を渡した実際の `claude -p` で、拒否リストの 30 項目、再帰削除の別名・省略形、既定と `--allow-nested-claude` の `claude` の拒否を確認した。`git status`・`git log`・単一ファイルの `Remove-Item` は通った。
- **計画との差分**: `Remove-Item` の再帰削除の拒否と、`SKILL.md` の注意書きを足した。
