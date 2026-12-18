---
type: Plan Step
status: implementing-in-progress
---

# Step 1: dogfood.py を全リポジトリ対応にし、Codex コアを使えるようにする

## やること

- 着手時に `uv run plans/snapshot_plan.py plans/refactor-sweep-agentflow` で初版を凍結する。
- dogfood.py の worktree・ブランチ・コミットの確認を、`workflow/` 固定から `--repo <アンブレラからの相対パス>` で選べるようにする。受け付けるのは `.gitmodules` のサブモジュール（`tools`・`agent-compat`・`skills`・`workflow`・`mcps`・`templates`・`infra`・`site`・`experiments`）とアンブレラ（`.`）。`start`・`cleanup`・`list` のすべてが対象。
- agentflow をどのコードで動かすかを `--runner main|worktree` で選べるようにする。既定は従来どおりで、`--repo workflow` かつプリセット `agentflow` のときだけ `worktree`、それ以外は `main`。このプランの実行は全部 `--runner main` を明示する（Step 3〜7 が agentflow 自身を直す実行を含むため）。
- 目標を `--goal-file <path>` でも渡せるようにする（対象表を含む長い目標文のため）。
- 汎用の検証プリセットを足す。
  - `python-package`: `--package <リポジトリ内のディレクトリ>` と `--import-root <相対パス>` を受け、ruff format・ruff check・pytest を流す。`--import-root` の既定は、`src/` があれば `src/`、無ければ `--package` 自身。
  - `ruff-only`: `--package` の下に ruff だけを流す。テストの無いスキルのスクリプト用。
  - 既存の `agentflow`・`automation`・`issue-to-pr` は `--repo workflow` の別名として残す。
- **解消数の測り方を決めて手順にする**。既定案: 取り込みの `merge --squash` の後、コミットの前に、メインのチェックアウトで `just analyze --only <tool>` を流して前後の件数を比べる。捨てる実行では、worktree に対して解析用の ruff 設定で `ruff check` だけを流す。結果は概要の「各 STEP の共通手順」5 に反映する。
- Codex を使えるようにする。
  - WSL 側に `codex` CLI とアンブレラの venv の codex extra を入れ、`command -v codex` が `/mnt/c/...` を指さないことを確かめる。
  - `workflow/agentflow/config.toml`（gitignore）に Codex のエイリアス `terra`（`gpt-6.1-terra`）と、todo_runner の worker の `limits.codex`（`max_items` 60〜120）を足す。同時に `limits.claude.max_budget_usd` を 5.0 から 1.0 に下げる。理由: todo_runner には実行全体の予算上限が無く、8 反復なら最大 $40 になる。
  - `CODEX_HOME=workflow/agentflow/logs/codex_home` で `codex login` する。dogfood.py の `LOG_DIR` がこの場所だから。AGENTS.md の例の `.agentflow/logs/codex_home` ではない。
  - `codex debug models` で ID を確かめる。確かめられたら `registry/models.yaml` の surface に `verified_at` を付ける。確かめられなければ一覧にある daily 相当の ID を使い、`config.toml` の note に「未確認」と書いて、ユーザーに伝えてから先に進む。
- 動作確認: 使い捨ての worktree（`--repo tools`、`--runner main`）で、1 ファイルの小さい書き換えを `todo_runner --commit` で `sonnet`・`terra` それぞれ 1 回流す。`minimal_agent` は読み取り専用で、Codex の `workspace_write`（WSL2 上で git worktree の中に書く経路）を試せないので、これに代えて todo_runner で確かめる。確認後は cleanup する（findings は書く）。

## 実行中に判明した変更

- 済: snapshot、`--repo`・`--runner`・`--goal-file`、`python-package`/`ruff-only`、`config.toml`（`terra`・`limits.codex` = `max_items 120`/`max_total_tokens 400000`・`max_budget_usd 1.0`）、SKILL.md（1.0.6）、概要の共通手順 5。サブモジュール（`tools`）とアンブレラ（`.`）で `git worktree add` → `list` → `cleanup` が動くことを手で確かめた。
- 追加: `--test-path`（`mcps/dynamic_prompt` はテストが `server/tests` にあり import 元の外）と `--deselect`、解消数を数える `count` サブコマンド（`report.json` を `--repo`・`--tool`・`--rule` で絞る）。`cleanup` は `--repo` を省くと `dogfood/<slug>` を持つリポジトリを探す。
- Codex: `@openai/codex` 0.178.0 を pnpm グローバルに入れた（agentflow が使うのは SDK 同梱の 0.172.0）。`codex_home` は `mkdir -p` が先に要る（無いと login が止まる。SKILL.md・agentflow AGENTS.md に追記）。`codex debug models` で `gpt-6.1-terra`・`gpt-6.2-sol`・`gpt-6.3-astra` を確認し `verified_at: 2026-12-18`。`config.toml` には minimal_agent にも `limits.codex` が要った（無いと設定エラー）。
- 動作確認: `--repo tools --runner main` で sonnet（pyinspect B904、$0.18、1 反復）・terra（azspeech SIM108、119,677 トークン、1 反復）とも成功・検証 pass。捨てて cleanup 済み。findings は `workflow/agentflow/dogfood/findings/20261218T0455{04Z-…-f36b,11Z-…-e56f}.md`。
- **未解決**: claude コアの `sonnet` が SDK 同梱の Claude Code 2.1.226 で退役した `claude-sonnet-5` に解決された。Step 2 の前に、比べる Claude のモデルを `claude-sonnet-5-5` にそろえる。

## 読むべきファイル・実行推奨Grep

**dogfood.py の前提を確認するため（優先度: 高）**

- 読む: `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` の、`WORKFLOW` 固定の箇所と、変更が要る周辺の処理。
  - `WORKFLOW` 固定の箇所: `git()` の既定の cwd、`check_main_checkout`、`registered_worktrees`、`run_ids_for` と `cmd_list` の `merge-base HEAD`、起動時の `Popen(cwd=worktree / SRC_IN_WORKTREE)`、`print` する片付けのコマンド。
  - `EDITABLE_PRESETS` と `verify_commands`。
  - `child_env` の `PYTHONPATH`。
- 読む: `workflow/.claude/skills/agentflow-dogfood/SKILL.md` — 手順の書き方（拡張分をここに足す）
- Grep: `--package agentflow --extra claude` — 起動コマンドが claude の extra しか入れていない箇所（Codex で止まる原因になる）

**Codex コアの前提を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/AGENTS.md` の「cores/codex」「セットアップ」 — 専用 home、`limits.codex`、ログイン手順
- 読む: `workflow/agentflow/config.example.toml` の Codex の例（`[models.terra]`・`limits.codex` の目安）
- 読む: `registry/models.yaml` の `gpt-6.1-terra` と `maintenance/docs/model-selection.md`（`verified_at` の付け方）

**検証プリセットと解消数の測り方を確認するため（優先度: 中）**

- 読む: アンブレラの `pyproject.toml` の workspace の `members` と `[tool.pytest]`。worktree のパッケージは workspace に入らないので、`PYTHONPATH` で worktree のコードを import させる。
- 読む: `maintenance/scripts/analysis/__main__.py` — 対象ルートを指定できないこと。解析用の ruff の設定ファイルの場所。
- 読む: `mcps/dynamic_prompt/`（`src/` と `server/` の両方を持つ）— `--import-root` を明示する必要がある例
- 読む: `tools/browser/pwdo/package.json`・`pwq/package.json` — TS の検証に何が要るか。この STEP では TS のプリセットは作らず、Step 4 で必要なら追加の STEP にする。

## 触るファイル

### 変更

- `workflow/.claude/skills/agentflow-dogfood/scripts/dogfood.py` — `--repo`・`--runner`・`--goal-file`・`--package`/`--import-root`・プリセット `python-package`/`ruff-only` を足す。起動コマンドの extra をモデルのコアに合わせる。
- `workflow/.claude/skills/agentflow-dogfood/SKILL.md` — 上の使い方とサブモジュールの取り込み（2 段階）を足し、`meta.version` を上げる
- `workflow/agentflow/config.toml`（gitignore。コミットしない） — `[models.terra]`・`limits.codex`・`max_budget_usd` の引き下げ
- `registry/models.yaml` — `codex debug models` で確かめられたら `gpt-6.1-terra` の codex surface に `verified_at`
- `plans/refactor-sweep-agentflow/00-overview.md` — 共通手順 5（解消数の測り方）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                        | 理由                                                                                                                                                                               |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--repo` で選んだリポジトリのメインのチェックアウトを基準に `git worktree add` する                                                                         | worktree はそのリポジトリの `.git` に登録される。サブモジュールの `.git` はアンブレラの `.git/modules/` を指すが、`git worktree` はそのまま動くはず。最初に手で 1 回試して確かめる |
| ログ・findings・設定は今まで通り `workflow/agentflow/` のものを使う                                                                                         | 実行記録を 1 か所で `runs` で引ける。cleanup の findings 確認もそのまま使える                                                                                                      |
| アンブレラ（`.`）を対象にした worktree はサブモジュールを checkout しない                                                                                   | `maintenance/` だけを直す実行には要らない。`--verify` もアンブレラの対象ディレクトリに絞る                                                                                         |
| 起動コマンドの `--extra` を `--model` のコアから決める（`terra` なら `codex`）                                                                              | 今は `--extra claude` 固定で、Codex の SDK が無いと起動時に止まる                                                                                                                  |
| `--goal-file` は中身を読んで todo_runner の引数に渡す。ファイルは worktree の外の `temp/refactor-sweep/` に置く                                             | worktree に置くとコミットに混ざる                                                                                                                                                  |
| `--runner main` では、起動時の cwd を worktree の `src` ではなくメインのチェックアウトの `workflow/agentflow/src` にし、`PYTHONPATH` に worktree を入れない | 直される側のコードでワークフローを動かさない                                                                                                                                       |

- 既存のプリセット名（`agentflow` など）と、findings に残る過去の起動コマンドを壊さない。
- 検証はアンブレラの venv で動く。そのため次の 2 つの穴がある。各 STEP の検証の選び方に効くので、SKILL.md にも書く。
  - editable インストールとコンソールスクリプトはメインのチェックアウトを指す。CLI をサブプロセスで呼ぶテストはメインのコードを試すので、worktree の変更を検証できない。
  - gitignore されたローカル設定（例: `tools/llm/aim/models.json`）は worktree に無い。それを読むテストは落ちる。対象のテストを `--deselect` するか、そのパッケージを対象から外す。
- Codex の `cost_usd` は null。`runs show` の費用列が空欄なのは正常。
- `codex login` はブラウザでの認証が要るので、ユーザーに頼む（エージェントは実行しない）。CLI のインストールもユーザーの了承を得てから。

## ルール更新ポイント

- `workflow/.claude/skills/agentflow-dogfood/SKILL.md`: `meta.version` を 1.0.5 から 1.0.6 に上げる。
  - 「2. 起動する」に `--repo`・`--runner`・`--goal-file`・新しいプリセットと、検証の穴を足す。
  - 「5. 取り込むか捨てる」に、サブモジュール・アンブレラを対象にしたときの取り込み先、2 段階コミット、解消数の測り方を足す。
  - frontmatter の前提のコメント（「workflow/ をメインのチェックアウトとして」）と description（「backlog の小さなタスク」）を、複数リポジトリを対象にできる形に直す。
- `workflow/agentflow/AGENTS.md`「ドッグフーディング」節に変更が要るかを確かめる（手順の正本はスキルなので、リンクだけなら不要）

## 進め方

- **実行主体**: メインのエージェント。直す道具そのものなので agentflow は使わない。`codex` のインストールとログインだけはユーザーが行う。
- **TODO化**: 次の 7 項目。dogfood.py の変更は `workflow/` の中でコミットし、アンブレラでポインタを更新する。
  1. snapshot
  2. dogfood.py の `--repo`・`--runner`・`--goal-file`
  3. 検証プリセット
  4. 解消数の測り方
  5. Codex の設定とログイン
  6. 両モデルでの todo_runner の動作確認
  7. SKILL.md
