---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-wsl-setup-drift.md](01-wsl-setup-drift.md) — WSL 端末のセットアップずれを解消する（コード変更なし＋README 追記）
- [ ] [02-research-remaining-sweep.md](02-research-remaining-sweep.md) — 未確認のスキル・ツール・フックを WSL で総ざらいする
- [ ] [03-linux-test-fixes.md](03-linux-test-fixes.md) — Linux で落ちるテストを直す
- [ ] [04-justfile-posix-recipes.md](04-justfile-posix-recipes.md) — PowerShell 専用の just レシピを Linux でも動かす
- [ ] [05-wsl-notify-backend.md](05-wsl-notify-backend.md) — agent-tooling の通知に WSL バックエンドを足す
- [ ] [06-linux-ci-guard.md](06-linux-ci-guard.md) — Linux での再発を CI で防ぐ（要ユーザー判断）
- [ ] [07-skills-python-invocation.md](07-skills-python-invocation.md) — スキルが素の `python` を呼んでいる箇所を直す（書き方はユーザー判断）

# WSL 対応 実装プラン - 概要

## 要件

- Windows・macOS で動いているスキル・ツール・フックのうち、WSL（Ubuntu 24.04、WSL2）で動かないものを見つけて直す。
- 「端末のセットアップが古い・足りない」ことによる不具合と、「コードが Linux/WSL を考慮していない」不具合を分けて扱う。前者はこの端末で手順を実行し、手順の不足だけを文書に足す。
- Windows・macOS での既存の挙動を壊さない。

## 2026-12-04 時点の調査で分かっていること

プラン作成時に WSL 上で実行・確認した結果。各ステップはこれを前提に書いている。

| 区分             | 症状                                                                                                                                                                                                                                                                    | 原因                                                                                                                                                                                                                           | 担当ステップ |
| ---------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------ |
| セットアップ     | Claude Code のフックが全て起動失敗している（`.claude/settings.json` が `"command": "python"`、WSL に `python` が無い）。サブモジュール 5 つ（skills/tools/agent-compat/site/workflow）も同じ                                                                            | 11/12 に古い skill-tools で生成したまま。現行の skill-tools は Linux では `python3` を出す（`tools/skill-tools/skill_tools/hooks/registrars.py` の `_python_command`）。必須になった `.claude/skill-tools.hooks.yaml` も未作成 | 01           |
| コード（スキル） | SKILL.md の動的注入 `` !`python …` `` が 24 ファイル、本文で `python x.py` を案内する md が約 65 ファイル。WSL には `python` が無いので全部失敗する                                                                                                                     | スキルが素の `python` を前提にしている（Windows・macOS では動く）                                                                                                                                                              | 07           |
| セットアップ     | `just links-check` が失敗（`workflow/.claude/skills/*` のリンク未作成、`workflow/_umbrella/maintenance-docs` が `info/exclude` 未登録）                                                                                                                                 | 宣言追加後に `just links-sync` 未実行。`links-sync --dry-run` は Linux（シンボリックリンク）で正常                                                                                                                             | 01           |
| セットアップ     | `infra`・`templates`・`mcps`・`experiments` に Git フックが無い                                                                                                                                                                                                         | `just sub-hooks-install` 未実行                                                                                                                                                                                                | 01           |
| セットアップ     | `codegraph`・`playwright-cli`・`pwq`・`pwdo`・`kilo`・`cline`・`copilot`・`code` が `/mnt/c/...`（Windows 側 pnpm/アプリ）に解決される。`codegraph` は Windows 側フォルダに Linux 用バンドルをダウンロードして動いた。`docker` は Windows の exe でデーモンに繋がらない | WSL 側に入れておらず、Windows の PATH が後ろに連結されている                                                                                                                                                                   | 01           |
| セットアップ     | `skill-tools`・`agents-rules`・`textgraph`・`aim` などリポジトリ自前の CLI が未導入                                                                                                                                                                                     | `uv tool install` 未実行                                                                                                                                                                                                       | 01           |
| コード           | 通知（`stop_alert`・`notify`）が WSL で鳴らない・出ない（`unsupported`）                                                                                                                                                                                                | `agent-compat/hooks/agent-tooling/agent_tooling/notify/__init__.py` のバックエンド表が `win32`/`darwin` だけ。Windows 実装は `winsound`/`tkinter` を同一プロセスで使うので WSL の Python からは使えない                        | 05           |
| コード           | `just infra-validate` 等 7 レシピが bash で壊れる。`infra/ai-logs/justfile` は全レシピが動かない（WSL 向けの `env-install`／`env-purge` を含む）                                                                                                                        | PowerShell 構文（`> $null`、`$env:`、`$LASTEXITCODE`、`Test-Path`、`Remove-Item`、`& "C:/…/bash.exe"`）と、全 OS に効く `set shell := ["C:/Program Files/Git/bin/bash.exe", …]`、素の `python`。5 つの justfile                | 04           |
| コード（テスト） | 7 テスト＋2 モジュールの収集エラーが Linux で失敗（詳細は 03）                                                                                                                                                                                                          | テストが Windows の前提（`python` コマンド名、APPDATA 配置、manylinux 非対応ホスト、winpty の import）で書かれている。vscode-profiles はテストが実ホームの `~/.cache` に書き込んでいる                                         | 03           |
| 問題なし         | pre-commit の check／secretlint／commitlint、`agent-compat-sync`、`links-sync --dry-run`、セッション記録フック（`agent_sessions.py` を `python3` で実行）、agent-tooling・agent-logs・agents-rules・web-research 系などのテスト                                         | —                                                                                                                                                                                                                              | —            |

## 実装ステップ

1. [01-wsl-setup-drift.md](01-wsl-setup-drift.md) — セットアップのずれを解消し、README に WSL 向けの注意を足す
2. [02-research-remaining-sweep.md](02-research-remaining-sweep.md) — 01 の後で、まだ実行していないスキル・ツール・フックを総ざらいし、見つかった不具合を 03〜05 に振り分ける（必要なら新しいステップを足す）
3. [03-linux-test-fixes.md](03-linux-test-fixes.md) — Linux で落ちるテストを直す
4. [04-justfile-posix-recipes.md](04-justfile-posix-recipes.md) — PowerShell 専用レシピに Unix 版を用意する
5. [05-wsl-notify-backend.md](05-wsl-notify-backend.md) — 通知の WSL バックエンド
6. [06-linux-ci-guard.md](06-linux-ci-guard.md) — Linux で workspace のテストを回す CI（範囲はユーザーに確認）。03・05 の完了後
7. [07-skills-python-invocation.md](07-skills-python-invocation.md) — スキルの `python` 呼び出し（プランレビューで追加）。01 の後ならいつでも着手でき、影響が大きいので 03〜05 より先に行う

実行順は 01 → 07 → 02 → 03・04・05（互いに独立）→ 06。03〜05 は 02 の結果で中身が増える可能性があるので 02 の後に着手する。

## 主要な決定事項

| 決定                                                                                                                   | 理由                                                                                                                              |
| ---------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| セットアップ由来の不具合はコードで回避せず、手順を実行して直す                                                         | skill-tools は既に Linux 対応済みで、生成物（gitignore 済み）が古いだけ。コード側で `python` を探すなどの回避は二重化になる       |
| WSL は「Linux」として扱い、Windows 連携が要る所（通知など）だけ WSL を別判定する                                       | `sys.platform` は `linux`。大半のコードは既に Linux 分岐を持つ。WSL 固有にするのは Windows のデスクトップに出す必要がある機能だけ |
| スキルの Python 呼び出しの書き方は 07 でユーザーと決める。フックと違い、端末ごとに生成し直す仕組みが無い               | フックは skill-tools が端末ごとに `python3`/`python` を書き分けるが、SKILL.md は全 OS で同じ文面が配布される                      |
| `appendWindowsPath` は切らず、必要な CLI を WSL 側に入れて Linux 側を優先させる                                        | `powershell.exe`（通知・スキルが使う）と `code` は Windows 側を使い続けたい                                                       |
| Windows・macOS で動いている挙動は変えない。テスト修正は「期待値を OS ごとに出し分ける」か「OS 依存の前提を外す」で行う | 依頼の範囲は WSL 対応。既存環境の回帰を避ける                                                                                     |
| サブモジュール内の変更はサブモジュールでコミットしてからアンブレラのポインタを更新する                                 | リポジトリ規約（[[repo-layout]] の「サブモジュール」）                                                                            |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `agent-compat/hooks/agent-tooling/agent_tooling/notify/wsl.py`（05）
- `agent-compat/hooks/agent-tooling/tests/` 配下の WSL 通知テスト（05）
- CI ワークフロー（06、置き場所はユーザー確認後に決める）

### 変更

- `README.md`（01。取得節に WSL の注意）
- `tools/interactive-cli-wrapper/tests/test_cli_session_lifecycle.py`・`test_session.py`（03）
- `tools/skill-tools/tests/test_hook_registrars.py`・`test_status_cmd.py`（03）
- `tools/pyinspect/tests/test_wheels.py`（03）
- `tools/vscode-profiles/tests/test_apply.py`（03、必要なら `tests/conftest.py`）
- `tools/llm/aim/tests/`（03）
- `maintenance/scripts/tests/test_registered_cli_versions.py`（03）
- `justfile`・`site/skills-site/justfile`・`docs/integrations/justfile`・`workflow/playwright-app/justfile`・`infra/ai-logs/justfile`（04）
- `maintenance/docs/justfile-conventions.md`・`maintenance/docs/index.md`（04。description を変えたら索引を再生成）
- `maintenance/docs/tool-conventions.md`（03。テストの OS 依存の規約の追記先候補）
- `agent-compat/hooks/agent-tooling/tests/test_notify.py`・`tests/claude_hooks/test_claude_only_hooks.py`（05）
- `maintenance/docs/hook-distribution.md`（01・05。端末を移ったときの手順、WSL の通知）
- SKILL.md 24 ファイル・本文 md 約 65 ファイルと、スキル執筆の規約文書（07）
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/__init__.py`・`AGENTS.md`、生成物 `agent_tooling/hooks/generated/*`（05）
- 02 の結果で増える可能性あり

## ルール更新ポイント

- スキルで Python を呼ぶときの書き方（Step7）: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` かスキル執筆の規約文書
- `README.md` の「取得」節（Step1）: WSL では `.claude/skill-tools.hooks.yaml` 作成と `hooks-install` を端末ごとに行うこと、Windows 側 PATH の CLI を拾うので WSL 側にも入れることを 1〜2 行
- `maintenance/docs/justfile-conventions.md` の「共通の型」（Step4）: 「このリポジトリは Windows 前提」を改め、PowerShell 構文のレシピには `[unix]` 版を対で置く、全 OS に効く `set shell` で Windows のパスを指さない、という規約
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`（Step5）: OS 表に WSL の行、判定方法
- テストの OS 依存の書き方（Step3）: 置き場所は Step3 で既存の規約文書を確認して決める（無ければ `maintenance/docs/tool-conventions.md` に節を足す）

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- サブモジュールを触るステップは、コミットが「サブモジュール内 → アンブレラのポインタ」の 2 段階になる（[[committing]] スキル参照）。
- Windows・macOS での動作確認は WSL からはできない。04・05 は Windows 実機での確認をユーザーに依頼する TODO を最後に置く。
