---
type: Plan
status: planning-breakdown
order: 4/7
depends_on:
  - ../skill-tools-project-registry/00-overview.md # 全ステップ完了していること（対象プロジェクトを台帳から得る）
  - ../skill-tools-skill-versioning/00-overview.md # 全ステップ完了していること（status が版の差を出す。Step3 の sync が lockfile を書き直す）
---

## 実装ステータス

- [ ] [01-status-command.md](01-status-command.md) — `status`: 入っているスキル・フックが最新か・drift があるかを一覧する
- [ ] [02-all-projects.md](02-all-projects.md) — `--all-projects`: update / sync を台帳の全スコープへまとめて実行する
- [ ] [03-sync-update.md](03-sync-update.md) — `sync-skills --update`: 追加・削除・更新を 1 コマンドで揃える

# skill-tools: 全プロジェクト操作 実装プラン - 概要

## 要件

- 1 つのプロジェクト、または台帳の全スコープについて、管理下のスキル・フックが最新か（古い・drift・カタログから消えた・source が違う）を、変更せずに一覧できる。
- `update-skills` / `sync-skills` / `hooks update` / `hooks sync` を、台帳の全スコープへまとめて実行できる。1 つのプロジェクトの失敗で残りを止めない。
- 中身の更新まで含めて、設定どおりの状態に 1 コマンドで揃えられる。

## 実装ステップ

1. [01-status-command.md](01-status-command.md) — 読むだけの `status`
2. [02-all-projects.md](02-all-projects.md) — 既存の変更系コマンドに `--all-projects`
3. [03-sync-update.md](03-sync-update.md) — `sync-skills --update` / `hooks sync --update`

## 主要な決定事項

| 決定                                                                        | 理由                                                                                                                 |
| --------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| 全スコープへの操作は既存の 1 スコープの処理を順に呼ぶだけにし、並列にしない | プロジェクトごとのロック・journal の仕組みをそのまま使える。台数はせいぜい数十で、並列化の利益より競合の危険が大きい |
| source は同じ識別子ごとに 1 回だけ作り、プロジェクト間で使い回す            | GitHub source は API 呼び出しが多い（サブモジュールを辿る）。プロジェクトごとに作るとレート制限に当たる              |
| プロジェクトごとの設定（`skill-tools.yaml`）はそれぞれのルートで読み直す    | `--project-dir` と同じ規則。source の違うプロジェクトは「source が違う」として飛ばし、暗黙に切り替えない             |
| `sync-skills` の既定の挙動（中身を更新しない）は変えず、`--update` を足す   | 既存の利用者・スキルの手順の挙動を変えない                                                                           |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/skill_tools/cli/status_cmd.py`
- `tools/skill-tools/skill_tools/projects/fleet.py`
- `tools/skill-tools/tests/test_status_cmd.py` / `test_all_projects.py`

### 変更

- `tools/skill-tools/skill_tools/cli/__init__.py` / `skills.py` / `hooks.py` / `arguments.py`
- `tools/skill-tools/tests/test_skills_sync.py` / `test_hooks_sync.py`
- `tools/skill-tools/README.md` / `docs/commands.md` / `docs/projects.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`
- `maintenance/docs/skill-tools-contract.md`

## ルール更新ポイント

- `tools/skill-tools/docs/projects.md`（Step2）: 全スコープ操作の対象・順序・失敗時の扱い・終了コード。
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step3）: 「全部最新にしたい」→ `status --all-projects` で確認してから `update-skills --all-projects`、設定どおりに揃えたい → `sync-skills --update`。`meta.version` を上げる。
- `maintenance/docs/skill-tools-contract.md`（Step1）: コマンドの表に `status`。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節を参照。
