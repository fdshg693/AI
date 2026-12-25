---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-skill-tools-fixes: done
  02-windows-tests: done
  03-skill-docs: done
  99-wrap-up: paused
---

# skill-tools とスキルの細かい不具合の修正 - 概要

`component-dependencies` プラン（完了・削除済み。最終版は `6a0dc6a`）の途中で見つかり、範囲外だったものをまとめて直す。元のメモ: [rough/01-initial-idea.md](rough/01-initial-idea.md)

## 要件

- wheel で入れた `skill-tools` でも `--version` が版を出す。
- Windows で複数の `skill-tools` を同時に動かしても、ロックの取得で `Permission denied` にならない。
- README の導入手順から、GitHub source に `GITHUB_TOKEN` が要る場面が分かる。
- `tools/skill-tools` のテストと `test_upstream_docs_sync.py` が Windows で全件通る。
- スキル本文の、今は無いスキル名を直す。
- GitHub の remote が無いリポジトリでも `gh-pr` スキルを読み込める。

対象外:

- `gh-pr` の fork 対応（非対応と明記するだけ）
- 本文に残る古いスキル名の自動検査
- `oss-notes` テンプレートへの `gh-pr` の同梱

## 実装ステップ

1. [01-skill-tools-fixes.md](01-skill-tools-fixes.md) — `tools/skill-tools` 本体のロックと `--version`、README（`tools` サブモジュール）
2. [02-windows-tests.md](02-windows-tests.md) — Windows で落ちるテスト（`tools` サブモジュールとアンブレラ）
3. [03-skill-docs.md](03-skill-docs.md) — 古いスキル名と `gh-pr`（`skills` サブモジュール）
4. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

ステップどうしは独立していて、順番を入れ替えてもよい。ただし Step 2 の「全件通る」は、Step 1 のロックの修正が前提。

## ユーザーへの確認事項と回答

- 2026-12-25 `gh-pr` の fork 対応 → 対応しない。非対応と本文に書く。
- 2026-12-25 古いスキル名の検査 → 足さない。試作では 156 件の `SKILL.md` から 3 件が出て、本物は今回直す 2 件、残りの `context7-mcp`（MCP サーバー名）は誤検出だった。

## 主要な決定事項

| 決定                                                      | 理由                                                                                                                                             |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| 同時追記の失敗は本体の不具合として直す                    | Windows では、ロックを取る前に同じバイトを読む処理が、他プロセスのロック中に `PermissionError` になる。4 プロセスで再現した                      |
| 同じ処理がある `file_lock.py` も一緒に直す                | プロジェクトの導入ロックと台帳が使う。4 プロセス×100 回のうち 24 回失敗した。`events.py` は警告で済むが、こちらはコマンドの失敗につながる        |
| `hooks upstream --patch` の本体は直さない                 | `--patch <ファイル>` で保存した patch は Windows でも `git apply --check` を通った。テストが `write_text` で保存し、改行を二重に変換していただけ |
| `registry/device-setup.yaml` に `GITHUB_TOKEN` は足さない | 要るのは GitHub source を使う端末だけで、上限に当たればエラー文が設定を案内する                                                                  |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/tests/test_file_lock.py`
- `skills/plugins/coding/skills/gh-pr/pr-list.py`

### 変更

- `tools/skill-tools/`: `skill_tools/file_lock.py`、`skill_tools/projects/events.py`、`skill_tools/cli/__init__.py`、`README.md`、`CHANGELOG.md`、`pyproject.toml`、`docs/cli-reference.md`（生成物）
- `tools/skill-tools/tests/`: `test_cli.py`、`test_index_entries.py`、`test_upstream.py`、`test_hooks_upstream.py`
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`、`maintenance/scripts/tests/test_upstream_docs_sync.py`
- `skills/plugins/cc-knowledge/skills/claude-code-memory/SKILL.md`、`skills/plugins/coding/skills/review/SKILL.md`、`skills/plugins/coding/skills/gh-pr/SKILL.md`・`README.md`
- アンブレラのサブモジュールのポインタ（`tools`・`skills`）と、コミット時のフックが作る生成物

## ルール更新ポイント

- `AGENTS.md` や `maintenance/docs/` への追記は無い。
- 利用者向けの変更は `tools/skill-tools/CHANGELOG.md` に書く（Step 1）。
- ロックの前に読み書きしない理由は、`file_lock.py` の docstring に残す（Step 1）。

## 進め方

全ステップをメインのエージェントが順に進める。変更が小さいので委任しない。コミットは [committing](../../maintenance/plugin/skills/committing/SKILL.md) の 2 段階で行い、push はしない。
