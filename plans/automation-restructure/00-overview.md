---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01 稼働中の登録を止め、runner を独立したサブパッケージにする](01-runner-package.md)
- [x] [02 時刻トリガーをファイル単位で分割し、名前を汎用化する](02-timer-trigger.md)
- [ ] [03 ISSUE トリガーを automation へ移し、実行内容から切り離す](03-github-issue-trigger.md)
- [ ] [04 ISSUE→PR の処理を独立したアクション issue-to-pr にする](04-issue-to-pr-action.md)
- [ ] [05 文書・ワークスペースを更新し、新しい構成で再登録する](05-docs-and-cutover.md)

# workflow/schedule の再構成（トリガー・ランナー・アクションの分離）

## 要件

現状の問題:

- `schedule/ai-schedule` は AI と無関係な汎用の時刻スケジューラ（Windows タスク・macOS LaunchAgent への同期と単体実行）なのに `ai-` を名乗っている。
- 同じ `schedule/` の下に、意味の違う `schedule/issue-agent`（GitHub ISSUE の監視と、ISSUE から PR を作る Claude 実行）が並んでいる。
- トリガーと実行が密結合で、自由に組み合わせられない。
  - `issue-agent` は監視（検知・認可・試行記録）と実行内容（既定 worker = Docker で Claude → PR）を 1 パッケージ・1 つの `config.toml` で持つ。`[execution]` を省略すると既定 worker が暗黙に選ばれ、`tool:` ラベルの意味（対応/未対応）も監視側が知っている。
  - ISSUE 監視は Windows 専用の `scripts/check.ps1` 経由でしか時刻トリガーにつながらない。
  - 共通ランナーは `ai_schedule.runner` にあるため、`issue-agent` は時刻スケジューラのパッケージ全体に依存している。
  - 時刻ジョブは「いつ」「何を」「旧 PowerShell 形式」を 1 つの `Job` モデルに持ち、`cli.py` に Windows 同期の手順が直書きされている。

ゴール:

- フォルダ・パッケージを「ランナー」「トリガー」「アクション」の 3 つの役割で分ける。トリガーは「いつ・何を契機に、どのトリガー値で」コマンドを起動するかだけを持ち、何を実行するかは共通のコマンド定義（`CommandSpec`）で設定する。
- どのトリガーにも任意のコマンドをつなげられる（時刻 → ISSUE 監視、時刻 → 任意コマンド、ISSUE ラベル → issue-to-pr、ISSUE ラベル → 任意コマンド）。
- 名前から役割が分かるようにする（`ai-` を外す、`schedule/` 配下の同居をやめる）。
- 1 ファイル 1 責務の粒度に分ける（CLI・設定・同期の差分計算・OS バックエンド・ISSUE の認可・試行記録など）。
- 既存の試行記録（SQLite）・ログ・ISSUE ラベル・作業ブランチ名・PR の運用を引き継ぐ。

## 目標の構成

```
workflow/
├── automation/                         # 旧 schedule/ai-schedule ＋ issue-agent の監視部分
│   ├── AGENTS.md / CLAUDE.md / README.md
│   ├── pyproject.toml                  # dist・コマンド名: automation（依存: typer, pyyaml, pydantic）
│   ├── config/
│   │   ├── timer.example.yaml          # 時刻トリガー（旧 jobs.example.yaml）
│   │   └── github-issue.example.yaml   # ISSUE トリガー（旧 config.toml の監視部分）
│   ├── automation/
│   │   ├── cli.py                      # `automation timer …` / `automation issue …` を束ねるだけ
│   │   ├── runner/                     # トリガーにもアクションにも依存しない
│   │   │   ├── command.py              # CommandSpec・TriggerArgument・resolve_argv
│   │   │   ├── process.py              # run_command・RunResult・POSIX のプロセスグループ
│   │   │   ├── process_windows.py      # Windows の Job Object
│   │   │   └── output.py               # RunResult の中継・ログファイル保存
│   │   └── triggers/                   # runner だけに依存し、互いに import しない
│   │       ├── timer/
│   │       │   ├── config.py           # Schedule・TimerJob・読み込み
│   │       │   ├── cli.py              # sync / list / run のサブコマンド
│   │       │   ├── fire.py             # 1 ジョブを解決してトリガー値を作り runner へ渡す
│   │       │   ├── sync.py             # 望ましい状態と登録の差分計算、OS の振り分け
│   │       │   └── backends/
│   │       │       ├── schtasks.py     # Windows タスクスケジューラ
│   │       │       └── launchd.py      # macOS LaunchAgent
│   │       └── github_issue/
│   │           ├── config.py           # repository・routes（label → CommandSpec）・上限・パス
│   │           ├── cli.py              # poll / attempts show|reset
│   │           ├── github.py           # 監視に必要な gh 呼び出しだけ
│   │           ├── authorize.py        # ラベル付与者の認可
│   │           ├── attempts.py         # SQLite の試行記録
│   │           └── poll.py             # 1 周期の検知 → 認可 → 記録 → 起動
│   └── tests/{runner,timer,github_issue}/
├── issue-to-pr/                        # 旧 issue-agent の worker（アクション）
│   ├── AGENTS.md / CLAUDE.md / README.md
│   ├── pyproject.toml                  # 依存: claude-docker, pydantic, python-dotenv
│   ├── config.example.toml             # models・agent 上限・worktree_root
│   ├── issue_to_pr/
│   │   ├── __main__.py                 # --repository owner/repo --issue-number N
│   │   ├── pipeline.py                 # ISSUE 取得 → Docker → コミット → push → PR 確認
│   │   ├── report.py                   # ISSUE 返信文の組み立てと投稿
│   │   ├── agent.py                    # model: ラベル解決と claude-docker 呼び出し
│   │   ├── prompts.py
│   │   ├── github.py                   # worker に必要な gh 呼び出しだけ
│   │   ├── git_target.py               # 対象 checkout の特定・保留 ref・push
│   │   ├── worktree.py                 # worktree の作成・パッチ適用・後片付け
│   │   ├── config.py
│   │   └── environment.py
│   └── tests/
└── claude-docker/                      # 変更なし（README のリンクだけ更新）
```

`workflow/schedule/` は削除する。組み合わせの例:

```mermaid
flowchart LR
    OS["Windows タスク / LaunchAgent"] -->|automation timer run| Timer["timer トリガー"]
    Timer --> Runner["runner"]
    Runner -->|"automation issue poll"| Issue["github_issue トリガー"]
    Runner --> Any["任意のコマンド"]
    Issue --> Runner2["runner"]
    Runner2 -->|"python -m issue_to_pr"| PR["issue-to-pr アクション"]
    Runner2 --> Any2["任意のコマンド"]
    PR --> Docker["claude-docker"]
```

## 実装ステップ

| 順序 | 変更                                                                                     | 完了条件                                                                                     |
| ---- | ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| 01   | 稼働中の登録を解除して控えを取り、`ai-schedule` を `automation` へ移して runner を分ける | 旧登録が残っていない。`automation.runner` の単体テストと `issue-agent` の既存テストが通る    |
| 02   | 時刻トリガーを分割し、CLI・OS の識別子・設定ファイル名を汎用化する                       | `automation timer sync/list/run` が両 OS のテストで通り、旧 `script`/`args` 形式が消えている |
| 03   | ISSUE 監視を `automation` の github_issue トリガーへ移し、routes で実行内容を選ぶ        | 監視が Docker・Claude・`issue_to_pr` を import せずに、設定したコマンドを起動できる          |
| 04   | 残った worker を `issue-to-pr` として独立させる                                          | `python -m issue_to_pr` を単体で起動でき、監視の設定を読まない                               |
| 05   | 文書・ワークスペース・ローカル設定を更新し、新構成で再登録して実機確認する               | macOS で時刻 → ISSUE 監視 → issue-to-pr の経路を確認。Windows は手順を用意して記録           |

## 主要な決定事項

- **名前**: 汎用の自動実行基盤を `workflow/automation/`（パッケージ・コマンド名 `automation`）、ISSUE から PR を作る処理を `workflow/issue-to-pr/` とする。`schedule` は時刻トリガーの意味に限られるため、ISSUE トリガーも含む基盤の名前には使わない。
- **パッケージの数**: runner と 2 つのトリガーは依存が軽く、同じ設定書式（`CommandSpec`）を共有するので 1 パッケージのサブパッケージにする。依存が重いアクション（claude-docker）は別パッケージにする。トリガーからアクションへは import せず、argv の起動だけでつなぐ。
- **依存の向き**: `triggers/*` → `runner` のみ。`runner` は何も import しない。トリガー同士は import しない。テストで import の向きを検査する。`issue-to-pr` は `automation` に依存しない。
- **トリガーとアクションの契約**: トリガーは名前付きのトリガー値を公開し、`CommandSpec`（`command`・`cwd`・`timeout_seconds`）の `{trigger: <名前>}` で引数に渡す。timer は `job_name`・`started_at`、github_issue は `repository`・`issue_number`・`label` を公開する。YAML の `{trigger: …}` 書式は既存と同じにする。
- **ISSUE 監視は時刻トリガーのジョブとして組む**: `check.ps1` をやめ、timer のジョブの `command` に `automation issue poll --config …` を書く。両 OS で同じ構成になる。
- **ルーティングはトリガー側、ラベルの意味はアクション側**: ISSUE トリガーは `routes`（ラベル → `CommandSpec`）だけを持つ。既定 worker への暗黙のフォールバック、`supported_tool_labels`、未対応ラベルへの返信、`tool:` ラベルの検証は廃止する。`model:` ラベルの解釈は issue-to-pr が持つ。
- **設定ファイル**: automation の 2 トリガーは YAML（`config/timer.yaml`・`config/github-issue.yaml`）にそろえ、CLI の引数で設定ファイルを渡す。モデルを扱うのは issue-to-pr だけなので、`config.toml` は issue-to-pr にだけ置く（[coding-conventions](../../workflow/docs/coding-conventions.md) の例外の記述を更新）。
- **後方互換を持たない**: 旧 `script`/`args`（PowerShell 直接登録）、`ISSUE_AGENT_*` 環境変数、旧 OS 識別子（`\AI-Schedule\`、`com.fdshg693.ai-schedule.*`、`~/Library/Logs/ai-schedule/`）は移行手順で切り替えて削除する。どのみち全ジョブの再登録が必要なため、互換層を残さない。
- **引き継ぐ識別子**: GitHub 上に見える作業ブランチ名 `issue-agent/issue-<N>` と保留 ref `refs/issue-agent/…`、SQLite のスキーマ（ISSUE 番号がキー）はそのまま使う。既存の PR の再利用と、試行済み ISSUE のスキップを壊さないため。
- **git の履歴**: `git mv` でディレクトリを移してからファイルを分割し、移動と内容変更をコミットで分ける。
- **既存プランとの関係**: [schedule-trigger-runner](../schedule-trigger-runner/00-overview.md) と [ai-schedule-macos](../ai-schedule-macos/00-overview.md) は、04 の Windows 実機確認などが残っている。旧構成の確認は構成変更後に意味を失うため、残りの確認項目は本プランの 05 に引き継ぐ。`depends_on` は置かず、両プランの 04 に引継ぎ先を書き、本プランの 05 で完了扱いにする。

## 変更/新規ファイル一覧

- `workflow/automation/`（新規、`schedule/ai-schedule` を `git mv`）— runner・timer・github_issue、設定例、テスト、文書
- `workflow/issue-to-pr/`（新規、`schedule/issue-agent` を `git mv`）— worker、設定例、テスト、文書
- `workflow/schedule/`（削除）— `AGENTS.md`・`CLAUDE.md`・`issue-agent/scripts/check.ps1` を含む
- `workflow/README.md`・`workflow/docs/coding-conventions.md`・`workflow/claude-docker/README.md` — 構成図、設定の例外、リンク
- アンブレラの `pyproject.toml`・`uv.lock`・`registry/local-configs.yaml` — workspace member、ローカル設定の登録
- `plans/schedule-trigger-runner/04-migration.md`・`plans/ai-schedule-macos/04-operation-and-verification.md` — 残作業の引継ぎ先

## ルール更新ポイント

- `workflow/automation/AGENTS.md`（新規）: runner・トリガーの責務、import の向き、トリガー値の一覧、新しいトリガーの追加手順を書く（02・03 で追記）。
- `workflow/issue-to-pr/AGENTS.md`（新規）: 入力（引数・`.env`・`config.toml`）、GitHub に見える識別子を変えないこと、タイムアウトの関係を書く（04）。
- `workflow/README.md`: 「エージェントの自動実行」節を「トリガーとアクション」の構成に書き換える（05）。
- `workflow/docs/coding-conventions.md`: `schedule/issue-agent/config.toml` の例と、`ai-schedule` の `jobs.yaml` 例外を新しい名前に直す（05）。

## 進め方

メインのエージェントが 01 → 05 の順に進める。各ステップの中で「`git mv` だけのコミット」と「分割・変更のコミット」を分け、ステップごとにテストを通してから次へ進む。01 の最初の TODO（稼働中の登録の解除と控え）が終わるまでコードに手を付けない。
