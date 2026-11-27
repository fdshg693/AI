---
type: Plan
status: planning-breakdown
order: 2/7
depends_on:
  - ../skill-tools-docs-and-surface.md # 完了していること（説明を docs/ の分割先へ書くため）
blocks:
  - ../skill-tools-fleet-ops/00-overview.md # 本プラン完了後に着手可（全プロジェクト操作は台帳で対象を見つける）
  - ../skill-tools-install-report.md # 本プラン完了後に着手可（集計は台帳とイベント記録を読む）
  - ../skill-tools-unmanaged-discovery/00-overview.md # 本プラン完了後に着手可（adopt がイベントを記録し、--all-projects が台帳を使う）
---

## 実装ステータス

- [ ] [01-ledger-module.md](01-ledger-module.md) — 台帳（`projects.json`）とイベント記録（`events.jsonl`）のモジュール
- [ ] [02-record-on-operations.md](02-record-on-operations.md) — 管理操作のたびに台帳とイベントへ記録する
- [ ] [03-projects-command.md](03-projects-command.md) — `projects list / scan / prune` コマンドと既存プロジェクトの取り込み

# skill-tools: プロジェクト台帳 実装プラン - 概要

## 要件

- skill-tools が管理するプロジェクト（`.skill-tools/manifest.json` を持つディレクトリ）と `--global` を、この PC 単位の台帳に自動で記録する。
- スキル・フックの install / update / remove を、時刻付きのイベントとして追記で記録する（後続の [install-report](../skill-tools-install-report.md) が「累計インストール回数」を出すため）。
- 台帳の確認・掃除・既存プロジェクトの取り込みを `skill-tools projects` で行える。
- 実際にスキルが呼ばれたかは記録しない（呼び出しのトラッキングは対象外）。

## 実装ステップ

1. [01-ledger-module.md](01-ledger-module.md) — 台帳とイベント記録の読み書き・ロック・保存場所
2. [02-record-on-operations.md](02-record-on-operations.md) — 既存の管理操作（skills・hooks・sync・global）から記録を呼ぶ
3. [03-projects-command.md](03-projects-command.md) — `projects` コマンドと、ストアの `referrers.json`・ディレクトリ走査からの取り込み

## 主要な決定事項

| 決定                                                                                                                                                                       | 理由                                                                                                                 |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| 台帳は状態ディレクトリ（`SKILL_TOOLS_HOME`、無ければ `%LOCALAPPDATA%\skill-tools` / `$XDG_STATE_HOME/skill-tools`）の `projects.json`、イベントは同じ場所の `events.jsonl` | `global/`・`store/` と同じ「キャッシュではない状態」の置き場。キャッシュを消しても台帳は残る                         |
| 台帳が持つのはプロジェクトのルートの絶対パスと時刻だけ。何が入っているかは毎回各プロジェクトの manifest を読む                                                             | 正本を manifest 1 か所に保つ。台帳に中身を複製すると、手作業や旧版の skill-tools での変更とずれる                    |
| 台帳・イベントの書き込み失敗は警告だけにし、コマンドの成否・終了コードを変えない                                                                                           | 台帳は集計と一括操作のための補助情報で、インストール自体の正しさには関わらない（Run logs と同じ扱い）                |
| 範囲はこの PC だけ。複数 PC の集計はしない                                                                                                                                 | 外部へ送る仕組みが要り、個人情報（パス）を扱うことになる。`report --json` の出力を手で合算できる形にしておけば足りる |
| イベントはスキルとフックの両方を記録し、`kind` で区別する                                                                                                                  | 記録のコストは同じで、後からフックの集計が欲しくなったときに過去分が残っている                                       |
| 同じスコープでの入れ直しは `install` でなく `reinstall` として記録する（詳細は Step2）                                                                                     | 指標「累計インストール回数」の水増しを防ぐ                                                                           |
| 新しい設定キー `projects.record` はグローバル設定でだけ読む                                                                                                                | 旧版の skill-tools は未知のトップレベルキーで止まる。コミットされ得るプロジェクトの設定に書かせない                  |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/skill_tools/projects/__init__.py` / `ledger.py` / `events.py`
- `tools/skill-tools/skill_tools/cli/projects_cmd.py`
- `tools/skill-tools/tests/test_projects_ledger.py` / `test_projects_events.py` / `test_projects_cmd.py`
- `tools/skill-tools/docs/projects.md`

### 変更

- `tools/skill-tools/skill_tools/config/__init__.py`
- `tools/skill-tools/skill_tools/cli/__init__.py` / `skills.py` / `hooks.py` / `store_cmd.py`
- `tools/skill-tools/skill_tools/install/store.py`
- `tools/skill-tools/tests/conftest.py`
- `tools/skill-tools/pyproject.toml`（版を上げる。minor）
- `tools/skill-tools/README.md` / `docs/configuration.md` / `docs/commands.md` / `docs/safety.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`
- `maintenance/docs/skill-tools-contract.md`

## ルール更新ポイント

- `tools/skill-tools/docs/projects.md`（Step3, 新規）: 台帳の場所・中身・自動記録の範囲・プライバシー（絶対パスを持つ、外へ送らない）・無効化の方法。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step3）: 「どのプロジェクトに入れたか分からない」ときは `projects list` を使う、という判断基準を追記し `meta.version` を上げる。
- `maintenance/docs/skill-tools-contract.md`（Step3）: 目的別コマンドの表に `projects` を追加。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節を参照。
