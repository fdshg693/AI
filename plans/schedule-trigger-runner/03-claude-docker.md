---
type: Plan Step
status: implementing-done
---

# 03 Claude の Docker 実行を独立

## やること

`workflow/claude-docker/` を新設し、Claude Agent SDK の起動、使い捨てコンテナ、モデルと実行上限、終了状態と成果物の返却を所有させる。既存の ISSUE worker からも同じ単体実行入口を呼び出せるようにする。

## 読むべきファイル

- [issue-agent の dispatch.py](../../workflow/schedule/issue-agent/issue_agent/dispatch.py)、`worker.py`、`worktree.py`、`deny_permissions.json` — SDK に渡す設定、モデル解決、成果物の検証、PR・返信・後片付け。
- [sandbox の運用ルール](../../workflow/sandbox/AGENTS.md)、`sandbox/docker/`、`sandbox/orchestrator/run_agent.py` — 再利用できるイメージ構成、管理設定、リソース制限、終了処理。
- [workflow のコーディング規約](../../workflow/docs/coding-conventions.md) — モデル設定、費用・時間の上限、最小権限、プロンプト、ログ。

## 触るファイル

- `workflow/claude-docker/`（新規） — 単体実行 CLI、Dockerfile と管理設定、設定例、実行と隔離のテスト、利用手順。
- `workflow/schedule/issue-agent/issue_agent/{dispatch,worker,config}.py`、`config.example.toml`、`pyproject.toml`、`tests/` — Claude 呼び出しを切り出し、既存モデル選択と ISSUE 結果処理を Docker 側の入出力へ接続する。
- アンブレラの `pyproject.toml`、`uv.lock`、`registry/local-configs.yaml` と新フォルダの `.gitignore` — uv のパス依存、ローカル設定と秘密の管理。
- `workflow/schedule/issue-agent/issue_agent/{github_ops,worktree}.py` と `deny_permissions.json` — ホスト側の成果物適用・push・PR 作成を整え、Claude の権限設定を Docker 側へ移す。

## 決定事項・注意点

- 単体実行の契約は、指定された作業入力、プロンプトとモデル選択を受け付け、終了コード・ログ・成果物を返す形にする。コンテナ内の Claude 実行には ISSUE 番号や監視設定を必須にしない。監視側は Claude Agent SDK や Docker に依存せず起動できるようにする。
- 既存 Docker 構成を出発点に非 root、使い捨て、CPU・メモリ・プロセス数と実行時間の上限を設ける。専用の作業領域と必要な API 接続だけを許可する。ホストのホーム、Docker ソケット、GitHub 認証情報やホスト環境変数一式を渡さない。隔離を利用できない環境では停止し、ホスト上での Claude 起動への自動切替を設けない。
- 入出力は専用の作業領域に限定し、既存 worktree の `.git` 参照やホストの Git 設定をコンテナへ共有しない。ホスト側の worker が成果物の対象・適用範囲を検証し、許可されたリポジトリと作業ブランチへの push、PR 作成・確認、ISSUE 返信を管理する。回復・再実行時は対象の remote とベースブランチを確認し、作成済み PR は再利用する。成功は GitHub 上で対象 PR を確認できた時点とする。
- モデルカタログ、`model:<alias>`、ターン数・予算・タイムアウトの既存設定は移行時に引き継ぐ。Docker 側と ISSUE 側でモデル設定の正本を二重管理しない。外側の worker タイムアウトの前にコンテナの制限と後片付けが働く構成にする。
- Docker 実行環境で、読み書き可能な範囲、ネットワーク制限、ホストの GitHub 認証情報が引き継がれないことを検証する。失敗、タイムアウト、外側の worker の強制終了でも、コンテナが回収されることを確認する。既存 `sandbox/` の設定を参照する際は、新しい起動経路で隔離の有効性を検証する。

## ルール更新ポイント

`workflow/claude-docker/AGENTS.md`、`CLAUDE.md`、`README.md` に起動方法と隔離・成果物の契約を記載する。ISSUE 側の `AGENTS.md` では Docker への接続と、ホストが担当する GitHub 操作に設計説明を更新する。

## 進め方

メインの実装担当が単体 CLI と隔離を検証してから、ISSUE worker との接続をレビューする。成果物がない場合や不正な場合にも PR を作らないことを確認する。

## 計画との差分

- `claude-docker` を `issue-agent` のローカルパス依存としてアンブレラの lock に含めた。これにより `workflow/` の単体 clone でも既存の `uv run --project` 手順で起動できる。
- Docker のネットワークを無効化し、Anthropic API をホストで中継する方式にした。コンテナの Claude には読み取りと編集ツールを許可し、シェル実行とテストコマンドは利用できない。成果物は指定コミットに対する Git パッチとする。
