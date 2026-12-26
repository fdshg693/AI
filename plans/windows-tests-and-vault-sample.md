---
type: Plan
status: planning-breakdown
order: 1/2
blocks:
  - ./skill-tools-1-0/00-overview.md # skill-tools-windows-tests が done になれば、04-windows-ci に着手できる
steps:
  skill-tools-windows-tests: todo
  upstream-docs-sync-windows-tests: todo
  dogfood-powershell-deny: todo
  knowledge-vault-sample: todo
  wrap-up: todo
---

# Windows のテスト失敗と knowledge-vault サンプルの期限切れの修正 実装プラン

テンプレートの配布を実装している間（2026-12-23）に見つかった、以前からある問題を直す。作業のステップは独立していて、どちらから始めてもよい。

## やること

- **skill-tools-windows-tests**: `skill-tools` のテストのうち、Windows で失敗する次の 2 件を直す。
  - `test_index_entries.py::test_tool_entry_uses_the_readme_for_lexical_text_only` — テストが README を CRLF で書き、LF と比べている。
  - `test_projects_events.py::test_concurrent_appends_keep_every_line` — 並行して追記すると、`_append_lock` の `lock_file.read(1)` が `PermissionError` になる。
- **upstream-docs-sync-windows-tests**: `maintenance/scripts/tests/test_upstream_docs_sync.py` のうち、Windows で失敗する 7 件を直す。期待値のパス区切りが `/` になっている（2026-12-24 に確認）。
- **dogfood-powershell-deny**: `run_dogfood.py` の拒否リストが、Windows の `PowerShell` ツールでも効くようにする（2026-12-26 に追加）。
  - `EXTERNAL_WRITE_DENY` は `Bash(...)` だけなので、同じ項目を `PowerShell(...)` でも拒否する。今は `PowerShell(...)` を広く許可すると、`git push` などを止められない可能性がある。
  - `PowerShell(claude:*)`（既定）と、`--allow-nested-claude` のときの `PowerShell(claude *dangerously-skip-permissions*)`・`PowerShell(claude *bypassPermissions*)` が実際に拒否することを確かめる。`Bash` の同じ書き方は macOS（Claude Code 2.1.354）で確認済み。
- **knowledge-vault-sample**: サンプルを消さずに `validate.py --strict` を実行しても、終了コード 0 になるようにする。今は `next_due`（2026-10-25）が過ぎている警告 1 件で 1 になる（2026-12-26 に再現）。

## 読むべきファイル・実行推奨Grep

**並行した追記の失敗を直すため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/projects/events.py` — `_append_lock`・`_try_lock`・`_unlock`。Windows では、ロックを取る前に 1 バイト目を読み書きしている
- Grep: `msvcrt`（`tools/skill-tools/skill_tools/`） — 同じ形のロックがほかに無いか

**サンプルの直し方を決めるため（優先度: 高）**

- 読む: `templates/core/knowledge-vault/references/tools/vault/vaultlib.py` — 期限切れを警告する条件（`action_type` が `action_required` か `scheduled` で、状態が活動中）
- 読む: `templates/core/VERSIONING.md` — 版と CHANGELOG の上げ方

## 触るファイル

- 変更: `tools/skill-tools/tests/test_index_entries.py` — README を LF で書く
- 変更: `tools/skill-tools/skill_tools/projects/events.py` — Windows のロックの取り方
- 変更: `maintenance/scripts/tests/test_upstream_docs_sync.py` — パス区切りに左右されない比べ方
- 変更: `maintenance/plugin/skills/skill-dogfooding/scripts/run_dogfood.py`・`maintenance/scripts/tests/test_run_dogfood.py` — `PowerShell` の拒否
- 変更: `templates/core/knowledge-vault/references/vault/scopes/personal/entities/acme-notes/index.md` — 期限切れにならない形
- 変更: `templates/core/knowledge-vault/template.toml`・`CHANGELOG.md` — patch を上げる

## 決定事項・注意点

| 決定                                                              | 理由                                                                         |
| ----------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 並行した追記は、テストでなく `events.py` を直す                   | 実際の利用でも、同時に動いたコマンドの記録が失われうる                       |
| `core/idea-exploration/tests` の Windows でのエラーは対象にしない | `templates` の `5db21db`（2026-12-23）で `encoding="utf-8"` を足して修正済み |

- 未決定: サンプルの直し方。日付を先へ延ばすだけでは、いずれまた期限切れになる。`action_type` を変えるか、十分に遠い日付にするかを、期限の書き方の見本として残るかで決める。
- サンプルの `index.md` を変えると、生成されたダッシュボードなどの派生文書も同期が要る場合がある。`validate.py` の警告で確かめる。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。`skill-tools-windows-tests`・`upstream-docs-sync-windows-tests`・`dogfood-powershell-deny` は Windows の端末で行う（mac では失敗を再現できない）。`knowledge-vault-sample` はどの端末でもよい。
- 着手する前に、サンプルの直し方を決め、[plan-writing.md](guides/plan-writing.md) のプランレビューを 1 回受けて `ready` にする。
- 検証: Windows で `skill-tools` のテストと `test_upstream_docs_sync.py` が全件通る。サンプル入りの knowledge-vault で `validate.py --strict` が 0 で終わり、`check_template_versions.py` が通る。

## 報告事項

## 完了記録
