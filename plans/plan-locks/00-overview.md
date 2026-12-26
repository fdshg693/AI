---
type: Plan
status: planning-research
order: 2/2
depends_on:
  - ../split-plans-by-module/00-overview.md # 04-move-idle-plans まで完了していること（本プランも templates/plans/ へ移る）
steps: # 上から実行順
  01-research-remote-refs: todo
  02-lock-script: todo
  03-guides-and-release: todo
  04-adopt-in-this-repo: todo
  99-wrap-up: todo
---

# プランの着手ロック 実装プラン - 概要

## 要件

- 別の端末・worktree・エージェントが、同じプランに同時に着手するのを防ぐ。
- 誰が（端末・ブランチ・エージェント）、いつから着手しているかを、どの端末からも見られるようにする。
- 前の着手者の進捗が未マージの別ブランチにあるとき、次の着手者が着手時に気づけるようにする。
- テンプレート `plans` の任意機能にする。使わない導入先の手順は変わらない。

## 実装ステップ

1. [01-research-remote-refs.md](01-research-remote-refs.md) — GitHub と `claude-cloud` で、独自の ref への条件付き push が使えるかを確かめる
2. [02-lock-script.md](02-lock-script.md) — `plan_lock.py` とテスト
3. [03-guides-and-release.md](03-guides-and-release.md) — 手順をガイドに足し、版を上げる
4. [04-adopt-in-this-repo.md](04-adopt-in-this-repo.md) — このリポジトリで有効にし、`just plans` に着手者を出す
5. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                                            | 理由                                                                                                                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| リモートの git の ref `refs/plan-locks/...` をロックに使う（2026-12-26 ユーザー了承）                                           | 追加の基盤が要らず、端末をまたいで同時着手を防げる。SQLite は 1 台の中でしか効かない。GitHub Issue は担当者がアカウント単位で端末を区別できず、同時着手も防ぎにくい。`agent-mailbox` は依頼のやり取り用で、導入先に AWS を求めることになる |
| 作成・更新・削除は、すべて `--force-with-lease=<ref>:<今の値>` の条件付き push にする。作成は空の値（まだ無いこと）を条件にする | ローカルの bare リポジトリで、2 人目の作成と、古い値での更新が拒否されることを確認した（2026-12-26）                                                                                                                                       |
| 単位は 1 プラン。ステップ単位にはしない                                                                                         | 分割後のプランは 1 つのモジュールに収まり、1 つのプランを同時に進める必要が小さいため                                                                                                                                                      |
| 解放しても ref を消さず、最後のブランチとコミットを残す。消すのはプランを終わらせるとき                                         | 端末ごとに作業ブランチが違い、進捗が未マージのことがあるため                                                                                                                                                                               |
| 自動では失効させない。経過時間を表示し、奪うのはユーザーの了承後だけ                                                            | 動いている作業を、時間だけで放置とは決められないため                                                                                                                                                                                       |

## 変更/新規ファイル一覧

### 新規

- `templates/core/plans/plan_lock.py`
- `templates/core/plans/guides/plan-lock.md`
- `templates/core/tests/test_plan_lock.py`

### 変更

- `templates/core/plans/`（`AGENTS.md`・`guides/plan-execution.md`・`README.md`・`template.toml`・`CHANGELOG.md`）
- アンブレラ: `plans/`（取り込み）・`skill-tools.templates.lock`・`pyproject.toml`・`.prettierignore`（要れば）・`maintenance/scripts/plans/`・`maintenance/docs/branch-and-pr-workflow.md`・`registry/device-setup.yaml`

## ルール更新ポイント

- `templates/core/plans/guides/plan-lock.md`（Step 3, 新規）: ロックの手順の正本
- `plans/AGENTS.md` の「導入先固有の運用」（Step 4）: このリポジトリではロックを使うこと

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。Step 1 の `claude-cloud` での確認はユーザーに頼む。
