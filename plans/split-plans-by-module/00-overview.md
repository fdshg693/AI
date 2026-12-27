---
type: Plan
status: implementing-in-progress
steps: # 上から実行順
  01-checks-and-list: paused
  02-template-guide: done
  03-switch-links-and-rules: done
  04-move-idle-plans: in-progress
  05-move-active-plans: todo
  99-wrap-up: todo
---

# プランをモジュール単位に分ける 実装プラン - 概要

## 要件

- プランを、変更の中心になるリポジトリ（サブモジュールかアンブレラ）の `plans/` に置き、コードと同じコミットで更新できるようにする。
- サブモジュールの作業 1 単位ごとにアンブレラへコミットが要る状態をなくし、並列作業への干渉を減らす。
- 分けた後も、全リポジトリのプランの状態を 1 つのコマンドで見られるようにする。
- 対象外: 着手者を端末間で知らせるロック（[plan-locks](../../templates/plans/plan-locks/00-overview.md)）、同じ作業ツリーの中での並列作業の分離（既存の規約どおり worktree を分ける）。

背景の実測（2026-12-26、直近 2 週間のアンブレラ）: 648 コミットのうち 487 件が `plans/` を触り、内訳はプランだけが 243 件、サブモジュールのポインタと一緒が 182 件、その他と一緒が 62 件。

## 実装ステップ

1. [01-checks-and-list.md](01-checks-and-list.md) — 検査・除外設定を全リポジトリの `plans/` に広げ、一覧 `just plans` を作る
2. [02-template-guide.md](02-template-guide.md) — テンプレート `plans` に、複数リポジトリでの置き場所の指針を足す
3. [03-switch-links-and-rules.md](03-switch-links-and-rules.md) — 共有リンクをやめて実体のフォルダにし、置き場所とポインタ更新の規約を変える
4. [04-move-idle-plans.md](04-move-idle-plans.md) — 実行中でなく、実行中のプランからも参照されていないプランを移す・分割する
5. [05-move-active-plans.md](05-move-active-plans.md) — 実行中のプランと、そこから参照されているプランを、区切りのよい所で移す
6. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## 主要な決定事項

| 決定                                                                                                                                                                                                                 | 理由                                                                                                                                                                                                                              |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 置き場所は、変更の中心になるリポジトリの `plans/`。アンブレラには `registry/`・`maintenance/`・CI・全体方針のプランだけを置く（2026-12-26 ユーザー了承）                                                             | プランとコードを同じコミットに入れるため                                                                                                                                                                                          |
| 複数リポジトリにまたがる作業は、まず独立したプランに分ける。順序の調整が要るときだけ、アンブレラに薄い親プランを置く                                                                                                 | 1 つのプランにいくつものサブモジュールの作業が混ざるのを避けるため                                                                                                                                                                |
| ルール（`AGENTS.md`・`guides/`・`references/`・`lint_plans.py`）の正本はアンブレラの `plans/` の 1 か所。サブモジュールの `plans/` には入口の `AGENTS.md`・`CLAUDE.md` とプランだけを置く（2026-12-26 ユーザー了承） | 各サブモジュールに導入すると、テンプレートの更新も 9 回になるため                                                                                                                                                                 |
| リポジトリをまたぐ `depends_on`/`blocks` は書かない。順序は親プランに書く                                                                                                                                            | 単体で clone すると参照先が無い。`lint_plans.py` は渡したフォルダの外を指すと今でもエラーにするので、検査の追加は要らない                                                                                                         |
| アンブレラのポインタ更新は、ステップの完了時・中断時・push の前だけにする                                                                                                                                            | サブモジュールのコミットごとに更新すると、プランを移してもアンブレラのコミットが減らないため                                                                                                                                      |
| アンブレラの生成処理の前の検査（`submodule_freshness_errors`）は残し、差が `plans/` だけのときは無視する。コミット済みで遅れているだけのポインタは、止められた側が一緒に進めてよい                                   | 生成処理は 4 つのサブモジュールの作業ツリーを読むので、検査を今回のポインタだけに絞ると、ほかの人の途中の変更が生成物に混ざる。作業単位ごとのコミットは壊れない粒度なので、進めても害は無い。未コミットの変更で止まるのは今と同じ |
| ロックは別のプランにし、分割を先に進める（2026-12-26 ユーザー了承）                                                                                                                                                  | ロックが無くても、分割だけで干渉と混乱の大半が減るため                                                                                                                                                                            |

### 移動先

| 今のプラン                                                                                   | 移動先                                                             | ステップ |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | -------- |
| `plan-locks`                                                                                 | `templates/plans/`                                                 | 04       |
| `auto-refactor-found-bugs`                                                                   | `workflow`・`tools`・`mcps`・`skills` に分割                       | 05       |
| `windows-tests-and-vault-sample.md`                                                          | `tools`（`skill-tools-1-0` に統合）・`templates`・アンブレラに分割 | 04       |
| `skill-tools-1-0`                                                                            | `tools/plans/`                                                     | 04       |
| `repo-learning-coach`                                                                        | `skills/plans/`                                                    | 04       |
| `agent-hook-kit`                                                                             | `agent-compat/plans/`                                              | 05       |
| `auto-refactor-improvements`                                                                 | `workflow/plans/`                                                  | 05       |
| `dependency-policy`・`remaining-actions-node24.md`・`maintenance-windows-fixes.md`・本プラン | 移さない                                                           | —        |

## 変更/新規ファイル一覧

### 新規

- `maintenance/scripts/plans/`（プランのルートの列挙と一覧）とそのテスト
- 各サブモジュールの `plans/AGENTS.md`・`plans/CLAUDE.md`

### 変更

- `maintenance/scripts/check/check_plans.py`・`check_versions.py`・`dependency_refresh_report.py`、`maintenance/scripts/precommit/__main__.py`、`maintenance/scripts/repo_git.py`、`maintenance/scripts/analysis/`、`registry/models.yaml`
- `.github/workflows/umbrella-check.yml`、`justfile`、`maintenance/scripts/justfile`
- `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/`（`cli.py`・`config.py`・`scope.toml`・`AGENTS.md`）
- `templates/core/plans/`（ガイド・版・CHANGELOG）と、導入済みの `plans/`・`skill-tools.templates.lock`
- 各サブモジュールの `.links.yaml`（`infra` 以外の `plans` の宣言、全体の `_umbrella/plans`）、`AGENTS.md`、`experiments/.gitignore`・`README.md`
- `AGENTS.md`、`README.md`、`README_EN.md`、`plans/AGENTS.md`（導入先固有の運用）、`registry/device-setup.yaml`（と生成物 `docs/integrations/device-setup.md`）、`maintenance/docs/`、`maintenance/plugin/skills/`

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`（Step 3）: `plans/` の置き場所の判定基準、共有をやめたこと、リンクを外す移行手順
- `plans/AGENTS.md` の「導入先固有の運用」（Step 3）: 置き場所・ポインタ更新の時期・リポジトリをまたぐ依存の禁止
- `maintenance/plugin/skills/committing/SKILL.md`（Step 3）: ポインタ更新の時期
- `maintenance/docs/lefthook-automation.md`（Step 1）: `plans-check` がサブモジュールでも動くこと

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。Step 5 は実行中のプランの区切りを待つので、ほかのステップと離れて終わってよい。
- 着手前に、ほかのセッションが `plans/` を編集していないかを `git status` で確かめる。
