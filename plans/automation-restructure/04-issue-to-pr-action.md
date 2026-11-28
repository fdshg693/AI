---
type: Plan Step
status: implementing-done
---

# 04 ISSUE→PR の処理を独立したアクション issue-to-pr にする

## やること

- `workflow/schedule/issue-agent` を `workflow/issue-to-pr` へ `git mv` し、モジュール `issue_agent` を `issue_to_pr` に改名する。
- 入口を `python -m issue_to_pr --repository owner/repo --issue-number N` にする。リポジトリは引数で受け取り、`config.toml` の `[github]` 節を削除する。
- ファイルを分ける。
  - `worker.py` → `__main__.py`（引数・設定・終了コード）、`pipeline.py`（旧 `run_worker`）、`report.py`（ISSUE 返信文と投稿、worktree の後片付け）
  - `dispatch.py` → `agent.py`。`model:` ラベルの解決と claude-docker の呼び出しだけを残し、`tool:` ラベルの検証とハンドラー表を削除する（どのラベルで起動するかはトリガーの routes が決める）。
  - `worktree.py` → `git_target.py`（対象 checkout の特定、保留 ref、push）と `worktree.py`（作成・パッチ適用・後片付け）
  - `github_ops.py` → `github.py`（worker が使う関数だけ）
- `config.py` を worker 専用にする（`models`・`limits`・`paths.worktree_root`）。`MonitorConfig`・`_BaseConfig.__getattr__` による節の平坦化・`_prepare` の節の削除をやめる。上書き用の環境変数を `ISSUE_TO_PR_*` に改名する。
- 依存から `automation`（旧 ai-schedule）を外す。

## 読むべきファイル

優先度高（パスの深さに依存する箇所を直すため）:

- `workflow/schedule/issue-agent/issue_agent/worktree.py` — `REPO_ROOT = ISSUE_AGENT_ROOT.parent.parent`、`create` の `"../../../ai-worktrees"` の特例、`branch_name`、`refs/issue-agent/…`
- `workflow/schedule/issue-agent/issue_agent/config.py` — `ISSUE_AGENT_ROOT`・`CONFIG_FILE`・`Limits` の検証（`agent_timeout_seconds < worker_timeout_seconds`）
- `workflow/schedule/issue-agent/issue_agent/environment.py` — `.env` の場所
- `workflow/schedule/issue-agent/issue_agent/worker.py`・`dispatch.py`

優先度中:

- `workflow/claude-docker/claude_docker/config.py` — `AgentLimits`・`Catalog`・`StrictModel`
- `workflow/claude-docker/README.md` — `ANTHROPIC_API_KEY` の探索順（`issue-agent/.env` を参照している）
- `workflow/schedule/issue-agent/tests/test_{worker,worktree,dispatch,config}.py`

実行推奨 Grep:

- `rg -n "ISSUE_AGENT_ROOT|issue-agent|issue_agent" workflow/claude-docker workflow/schedule/issue-agent`

## 触るファイル

- `workflow/schedule/issue-agent/` → `workflow/issue-to-pr/`（`git mv`）
- `workflow/issue-to-pr/issue_to_pr/{__main__,pipeline,report,agent,git_target,worktree,github,config,environment,prompts}.py`（分割・改名・変更）
- `workflow/issue-to-pr/pyproject.toml`（変更）— name・description・依存・パス依存 `../claude-docker`
- `workflow/issue-to-pr/config.example.toml`（変更）— `[github]`・`[execution]`・監視用の `[paths]` を削除
- `workflow/issue-to-pr/.env.example`・`.gitignore`（必要なら変更）
- `workflow/issue-to-pr/tests/`（旧テストを分割に合わせて移す）
- `workflow/issue-to-pr/AGENTS.md`・`README.md`（書き換え）
- `workflow/claude-docker/claude_docker/` の `.env` 探索箇所と `README.md`（変更）— `issue-agent/.env` を `issue-to-pr/.env` に
- アンブレラの `pyproject.toml`・`uv.lock`（変更）— workspace member のパス

## 決定事項

- `REPO_ROOT` は `workflow/issue-to-pr` から 1 階層上（`workflow/`）になる。`parent.parent` のままだとアンブレラを指し、`(REPO_ROOT, REPO_ROOT.parent)` の探索がずれる。`worktree_root` の既定値と特例も、新しい深さで同じ場所（アンブレラの外の `ai-worktrees`）に解決する値に直し、テストで解決先を固定する。
- 作業ブランチ名 `issue-agent/issue-<N>` と `refs/issue-agent/…` は変えない。GitHub 上の既存の PR と、中断した試行の再開に使われるため。コードには「外部に見える識別子のため旧名のまま」とコメントを残す。
- 全体のタイムアウト（旧 `worker_timeout_seconds`）は issue-to-pr の `limits.total_timeout_seconds` として残し、`agent_timeout_seconds` より長いことを検証する。トリガー側の route の `timeout_seconds` はこれより長くする必要があるが、パッケージをまたぐため検証できない。README と設定例の両方に書く。
- 引数で受け取る `--repository` は、今の `resolve_target` の正規表現で検証する。トリガーから来る値も外部入力として扱う。
- 注意: `model:` ラベルの解決には ISSUE のラベル一覧が必要なので、`pipeline.py` の最初の `get_issue` は残す。

## ルール更新ポイント

- `workflow/issue-to-pr/AGENTS.md`（新規相当）: 入力（引数・`.env`・`config.toml`）、GitHub に見える識別子を変えないこと、タイムアウトの関係、claude-docker との境界を書く。

## 進め方

メインのエージェントが進める。TODO は「`git mv` と改名（1 コミット）」「入口と config の分離」「ファイル分割」「`REPO_ROOT`・`worktree_root` の修正とテスト」「claude-docker 側の参照更新」の 5 つ。

## 実行中に判明した変更

- `automation` はこれまで issue-agent のパス依存経由でだけアンブレラの venv に入っていたため、依存を外すのに合わせてアンブレラの workspace member に加えた（`exclude` は `workflow/claude-docker` だけ）。
- `worktree_root` の既定値 `../../../ai-worktrees` は新しい深さで `C/ai-worktrees`（アンブレラの親）に直接解決するので、旧来の特例を削除した。対象が `workflow/` のときの置き場は旧 `AI/ai-worktrees` からアンブレラの外へ変わる。
- 例外名を `GitError`・`GitHubError`・`agent.ModelLabelError`・`pipeline.PipelineError` に整理し、終了コードは 0（PR 確認）・1（失敗）・2（引数・設定の不正）にした。
- `claude-docker` のコードに `issue-agent/.env` の参照はなく、README のリンクだけを直した。`automation/README.md` に残る旧 issue-agent README へのリンクは 05 で直す。
