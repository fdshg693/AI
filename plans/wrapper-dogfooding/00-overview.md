---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-run-record.md](01-run-record.md) — 実行 ID・実行ディレクトリ・イベントと反復ごとの記録（common）
- [x] [02-runs-cli.md](02-runs-cli.md) — 記録を引く CLI `runs.py`
- [x] [03-commit-step.md](03-commit-step.md) — 反復ごとの強制コミット（`--commit`）
- [x] [04-verify-step.md](04-verify-step.md) — 反復ごとの検証コマンドと、失敗のプロンプト注入（`--verify`）
- [x] [05-dogfood-skill.md](05-dogfood-skill.md) — スキル `wrapper-dogfood`・補助スクリプト・`wrapper/dogfood/`・スキルのリンク
- [ ] [06-first-dogfood.md](06-first-dogfood.md) — 1 回目のドッグフーディング（todo_runner × haiku）と、findings によるプランの手直し

# wrapper ドッグフーディング・改善フロー 実装プラン - 概要

> ラフプラン: [rough/01-initial-idea.md](rough/01-initial-idea.md)（現状の調査・機能候補・スキル案の検討経緯はそちら）

## 要件

- `workflow/wrapper` のワークフローに、このリポジトリのコード（wrapper 自身を含む）を実際に直させ、その過程でワークフローの改善点（findings）を見つけるサイクルを、スキル `wrapper-dogfood`（`workflow/.claude/skills/`。アンブレラの `registry/ai-tools.yaml` には載せない）で回せるようにする。
- 対象は `todo_runner` から始める。エージェントは Claude の `haiku`（安いモデル）を既定にする。
- 実行 ID から、エージェント呼び出しのログ・イベント・反復ごとの状態・コミット・検証結果を後から引けるようにする。
- サイクルを回しやすくする機能（反復ごとのコミット・検証）をワークフローの共通層に足す。既定では無効にし、今の使い方は変えない。

## 実装ステップ

1. [01-run-record.md](01-run-record.md) — `run_id` の採番、`logs/runs/<run_id>/`（`meta.json`・`events.jsonl`・`iterations/NN/`）、`agent.jsonl` への `run_id` / `iteration` の追記
2. [02-runs-cli.md](02-runs-cli.md) — `wrapper/runs.py`（`list` / `show`）。Claude のトランスクリプトへの案内を含む
3. [03-commit-step.md](03-commit-step.md) — `--commit`。`dogfood/` ブランチだけで、`--no-verify` で反復ごとにコミットし、トレーラで実行 ID と結び付ける
4. [04-verify-step.md](04-verify-step.md) — `--verify`。反復ごとにアプリがコマンドを実行し、記録し、失敗の末尾を次の反復のプロンプトに入れる
5. [05-dogfood-skill.md](05-dogfood-skill.md) — スキル本体、worktree の作成・片付けスクリプト、`wrapper/dogfood/`（backlog・findings）、`.links.yaml` へのスキル追加
6. [06-first-dogfood.md](06-first-dogfood.md) — 1 回目を回し、findings を元にこのプランと backlog を直す

01 → 02 → 03 → 04 は順に依存する（02 以降は 01 の実行ディレクトリに書き足す／読む）。05 は 01〜04 の CLI フラグと `runs.py` を前提に書く。06 は全ステップの後。

## 主要な決定事項

| 決定                                                                                                                                                | 理由                                                                                                                                                                                                                                                                                                           |
| --------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 最初の対象は `todo_runner`。共通層の機能は `todo_detail_runner` にも配線するが、ドッグフーディングは `todo_runner` だけで回す                       | コンポーネントが 1 つで失敗原因を切り分けやすい（ユーザー確認済み）。共通の振る舞いは `workflows/test_contract.py` で両ワークフローに掛ける規約（[wrapper/AGENTS.md](../../workflow/wrapper/AGENTS.md)「ワークフローの書き方」）があるため、配線だけは両方にする                                               |
| 記録（run_id・実行ディレクトリ）は常に有効。コミット・検証は CLI フラグで明示したときだけ                                                           | 記録は副作用がログ置き場だけで、普段の実行も後から追えるようにしたい。コミット・検証は作業ディレクトリと Git に触るので既定では無効                                                                                                                                                                            |
| 実行ディレクトリは `log_file` の親の `runs/`（既定 `wrapper/logs/runs/`）                                                                           | テストは `log_file` を一時ディレクトリに向けているので、引数を増やさずに実行ディレクトリもそこへ向く。`logs/` は gitignore 済み                                                                                                                                                                                |
| コミットステップは `dogfood/` で始まるブランチでだけ動き、`git commit --no-verify` を使う                                                           | lefthook を通すと失敗したコミットの分だけ記録が抜ける。`--no-verify` はユーザー確認済み。対象ブランチを限ることで、普段のブランチで hook を飛ばすコミットができないようにする。lint 相当は verify ステップで走らせて記録する                                                                                   |
| コミット・検証・state の設定は CLI フラグだけにし、`config.toml` にキーを足さない                                                                   | ドッグフーディング専用で、スキルのスクリプトがフラグを組み立てる。設定キーを足すと `config.py` の検証と `config.example.toml` の両方が要る。必要になったら設定へ移す                                                                                                                                           |
| findings・backlog は Git 管理の `wrapper/dogfood/` に置く。実行ログ本体（`logs/runs/`）は gitignore のままで、findings から `run_id` で指す         | ユーザー確認済み。ISSUE 連携（automation の github_issue → issue-to-pr）は回り始めてから考える                                                                                                                                                                                                                 |
| worktree はリポジトリの外（既定 `~/.local/share/wrapper-dogfood/worktrees/<name>`）に作り、動かす wrapper はメインのチェックアウトのものを使う      | アンブレラの中に置くと `rg`・`pytest` が重複して拾う。直される wrapper（worktree）と動かす wrapper（安定版）を分ければ、wrapper 自身を直すときも安全                                                                                                                                                           |
| 追加のスキルは `agent-logs-cli`・`claude-logs-investigate`・`systematic-debugging` の 3 つ。skill-tools ではなく `.links.yaml` の Junction で見せる | 候補の中身を読んで選んだ（選定表は [05-dogfood-skill.md](05-dogfood-skill.md)「スキルの選定」）。Junction はこのリポジトリでアンブレラのスキルを見せる正規の方法（[repo-layout](../../maintenance/docs/repo-layout.md)「サブモジュールを単体で開く」）。skill-tools は許可されているが、二つの仕組みを混ぜない |
| セッションの全文は `agent-logs` CLI に任せ、`runs.py` は実行単位の束ね（セッション・コミット・検証）だけを持つ                                      | `agent-logs show <session_id>` で wrapper の claude コアのセッションを全文読めることを確認済み（2026-12-02）。codex・cline コアはネイティブの記録が残らないので `events.jsonl` に頼る                                                                                                                          |
| 1 反復の順序を「エージェント → 成功なら `after_run` → 状態の写し → 検証 → コミット → 異常終了なら中断 → 前進判定」に組み替える（Step1）             | `todo_detail_runner` は `after_run` の中で todo.json を更新するので、その後でないとコミットと記録が反映前の状態になる（プランレビューの指摘）                                                                                                                                                                  |
| 対象は macOS。Windows は対象外                                                                                                                      | 検証コマンドの分割（`shlex.split`）と worktree の既定の置き場所が POSIX 前提                                                                                                                                                                                                                                   |
| Claude のトランスクリプトは `~/.claude/projects/*/<session_id>.jsonl` に残る（`setting_sources=[]` でも）                                           | 調査で確認済み（2026-12-02。過去の todo_runner の実行の `session_id` と一致するファイルがある）。`events.jsonl` は表示用の要約で足り、全文は `runs.py` からトランスクリプトへ案内する                                                                                                                          |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `wrapper/common/run_record.py` / `test_run_record.py`
- `wrapper/common/git_step.py` / `test_git_step.py`
- `wrapper/common/verify.py` / `test_verify.py`
- `wrapper/runs.py` / `wrapper/test_runs.py`
- `wrapper/dogfood/README.md` / `backlog.md` / `findings/.gitkeep`
- `.claude/skills/wrapper-dogfood/SKILL.md` / `scripts/dogfood.py` / `references/findings-template.md` / `references/task-ideas.md`

### 変更

- `wrapper/common/run_log.py` / `run.py` / `loop.py` / `cli.py`
- `wrapper/common/test_loop.py` / `test_run.py`
- `wrapper/workflows/todo_runner/todo_runner.py` / `test_todo_runner.py` / `test_output.py`
- `wrapper/workflows/todo_detail_runner/todo_detail_runner.py` / `test_output.py`
- `wrapper/workflows/test_contract.py` / `workflows/conftest.py`
- `.links.yaml`
- `wrapper/AGENTS.md` / `wrapper/common/AGENTS.md` / `wrapper/workflows/AGENTS.md` / `wrapper/workflows/todo_runner/AGENTS.md` / `wrapper/workflows/todo_detail_runner/AGENTS.md`
- `docs/coding-conventions.md`（§4・§7）
- `README.md`（workflow/ の一覧の wrapper の行）

## ルール更新ポイント

- `wrapper/common/AGENTS.md`（Step1・3・4）: ファイル一覧に `run_record.py` / `git_step.py` / `verify.py`
- `wrapper/AGENTS.md`（Step1〜5）: 「構成と依存の向き」の common の一覧と `runs.py`、`cli.py` の行のオプション一覧、「機能 → 置き場所」の表、「ワークフローの書き方」に `RunRecorder` を `run_loop` に渡すこと、実行記録と `runs.py` の節、`dogfood/` の節
- `wrapper/workflows/AGENTS.md`（Step1）: 「ワークフローを足すとき」に `RunRecorder` と `test_output.py` の `run_id` の置き換え
- `docs/coding-conventions.md` §4（Step5）: 使い捨ての dogfood worktree はルートごと workdir に渡してよい、という例外
- `wrapper/workflows/todo_runner/AGENTS.md`・`todo_detail_runner/AGENTS.md`（Step3・4）: `--commit` / `--verify` / `--verify-timeout` の説明
- `docs/coding-conventions.md` §7（Step1）: 反復するワークフローは起動ごとに `run_id` を振り、1 行ごとのログと実行ディレクトリをそれで結ぶ
- `README.md`（Step5）: wrapper の行にドッグフーディング（`wrapper/dogfood/` とスキル）を一言

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- コミットは各ステップの終わりに `committing` スキルで行う（このブランチ `mac` での通常のコミット。`--no-verify` は使わない）。
