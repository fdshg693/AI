---
type: Plan
status: implementing-in-progress
order: 1/2
blocks:
  - ../skill-tools-telemetry/00-overview.md # 本プランの Step2（FB の frontmatter・`fb list`）完了後に、送信側（Step4）へ着手可
---

## 実装ステータス

- [x] [01-changelog.md](01-changelog.md) — skill-tools に `CHANGELOG.md` を置き、版と記録を結び付ける
- [ ] [02-fb-version-and-status.md](02-fb-version-and-status.md) — FB に対象の版を記録し、`fb list` / `fb resolve` で修正済みかを分かるようにする
- [ ] [03-remove-missing.md](03-remove-missing.md) — フォルダが無い管理エントリを外せるようにする。`--keep-files` を足す
- [ ] [04-review-fixes.md](04-review-fixes.md) — 事後レビューで見つかった実装の問題（lockfile・イベント・台帳・adopt）を直す
- [ ] [05-docs-fixes.md](05-docs-fixes.md) — 事後レビューで見つかったドキュメントの問題を直す
- [ ] [06-agentflow-feedback.md](06-agentflow-feedback.md) — agentflow と `agentflow-cli` スキルへの FB 6 件に対応する
- [ ] [07-apply-to-environment.md](07-apply-to-environment.md) — この環境の CLI・スキル・フックを更新する

# skill-tools の FB 対応・残課題の修正・版の記録 実装プラン - 概要

> 元の依頼: [rough/03-request.md](rough/03-request.md)。元のラフプラン: [rough/01-remove-missing.md](rough/01-remove-missing.md)、[rough/02-review-findings.md](rough/02-review-findings.md)

## 要件

- `tools/skill-tools/fb/` に溜まっていた 8 件（原文は [rough/04-feedback.md](rough/04-feedback.md)）と、ラフプラン 2 本の課題を片付ける。
- FB に対象の版を記録し、その FB が修正済みかを後から判断できるようにする。
- skill-tools に変更履歴を持たせ、どの版で何が直ったかを分かるようにする。
- 最後に、この環境に入っている skill-tools と、配布済みのスキル・フックへ更新を適用する。

## FB 8 件の扱い

原文は [rough/04-feedback.md](rough/04-feedback.md)（見出しが下のファイル名）。元の FB ファイルは写した後に削除したので、Step7 で `fb resolve` する対象は無い。

| FB                                                     | 扱い                                                                                                                                  |
| ------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| `tools/agentflow/20261215-131704-fb.md`                | Step6。①VERIFY 列の理由と③ブランチ接頭辞は直す。②state ファイルの置き場所は変えず、回避策を書く                                       |
| `tools/agentflow/20261215-135612-fb.md`                | Step6。残りタスク数と再開方法の表示、前の run との結び付け                                                                            |
| `tools/agentflow/20261215-150017-fb.md`                | Step6。planner の model 指定、検証が失敗したままの完了                                                                                |
| `skills/agentflow-cli/20261215-131708-fb.md`           | Step6。途中の検証の失敗の読み方                                                                                                       |
| `skills/agentflow-cli/20261215-135616-fb.md`           | Step6。再開方法・反復数の目安・lint の警告                                                                                            |
| `skills/agentflow-cli/20261215-150021-fb.md`           | Step6。model の優先順・向いている課題の形                                                                                             |
| `skills/claude-logs-investigate/20261214-093935-fb.md` | **対応済み**（`skills` の `7076edc`、スキル 1.0.6）。記録先とシンボリックリンクは反映済み。「cost-state が 0 に戻る」は誤りと確認済み |
| `tools/agent-logs/20261214-093938-fb.md`               | **直さない**。前提の「0 から数え直される」が誤りで、今の集計が正しい。合算すると二重に数える                                          |

下 2 件の根拠は、完了して削除済みのプランにある（`git show e369a9d^:plans/claude-logs-resume-feedback.md`）。

## 実装ステップ

1. [01-changelog.md](01-changelog.md) — 以降のステップが変更を書き足せるよう、最初に置く
2. [02-fb-version-and-status.md](02-fb-version-and-status.md) — `skill-tools-telemetry` の旧 Step2 を引き取ったもの
3. [03-remove-missing.md](03-remove-missing.md)
4. [04-review-fixes.md](04-review-fixes.md) — `remove` イベントの数え方が 03 の「エントリだけ外す」にも掛かるため、03 の後
5. [05-docs-fixes.md](05-docs-fixes.md) — 04 の挙動が決まってから書く
6. [06-agentflow-feedback.md](06-agentflow-feedback.md) — `workflow` サブモジュールだけで完結し、01〜05 と並行できる
7. [07-apply-to-environment.md](07-apply-to-environment.md) — 01〜06 の後

## 主要な決定事項

| 決定                                                                                                                                         | 理由                                                                                                                                                                              |
| -------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FB には source の版（`version`）と、実際に入っていた版（`installed_version`）の両方を記録する                                                | 入っているコピーは source より古いことがある（今のグローバルの `skill-tools-cli` は 1.2.21、source は 1.2.22）。片方だけでは、直る前の版への FB かを判断できない                  |
| 対応状況は FB ファイルの frontmatter に持ち、`fb resolve --fixed-in <版>` で書く                                                             | どのツール・スキルにも同じ形で使える。変更履歴を持たない対象でも「どの版で直ったか」が残る                                                                                        |
| この段階では外部へ送信しない。FB はローカルのファイルのまま                                                                                  | 送信は [skill-tools-telemetry](../skill-tools-telemetry/00-overview.md) の範囲。AWS の構築が要り、今回の依頼には不要。記録した版は、送信の実装後にそのまま送られる                |
| CHANGELOG を置くのは skill-tools だけ                                                                                                        | 依頼の範囲。形が定まってから他のツールへ広げるかを決める                                                                                                                          |
| 挙動を変えるコミットごとに `HEAD` の次の版を手で決め、CHANGELOG の見出しと揃える。新機能はマイナー、修正はパッチ。プランには版番号を書かない | pre-commit は版が `HEAD` と同じときだけパッチを自動で上げる。手で上げておけば見出しの番号がずれない。バンプはコミット単位なので、先に番号を決めるとコミットの分け方次第で逆行する |
| フォルダが無いエントリは `--force` なしで外す（警告は出す）                                                                                  | 消すものが無く、失われるデータも無い。`--force` を要求しても安全にならない                                                                                                        |
| この環境への適用は `--dry-run` を見てから行い、`--force` は使わない                                                                          | 手で編集したスキルやフックを上書きしないため                                                                                                                                      |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/CHANGELOG.md`、`tools/skill-tools/tests/test_changelog.py`（01）
- `tools/skill-tools/skill_tools/feedback/records.py`・`versions.py`、`skill_tools/cli/fb_records_cmd.py`、`tests/test_fb_records.py`（02）

### 変更

- `tools/skill-tools/skill_tools/` — `feedback/`・`cli/`（01〜04）、`install/`・`projects/`（03・04）
- `tools/skill-tools/` — `pyproject.toml`・`README.md`・`AGENTS.md`・`docs/*.md`・`tests/`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md`（02・03）
- `maintenance/docs/tool-companion-skills.md`（02）、`maintenance/docs/tool-conventions.md`（01）、`maintenance/docs/skill-tools-contract.md`（05）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（05）
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（02）
- `workflow/agentflow/`、`workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`、`workflow/docs/coding-conventions.md`、`workflow/.claude/skills/agentflow-dogfood/SKILL.md`（06）

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（01）: 挙動を変えたら CHANGELOG に書き、版を手で上げる
- `maintenance/docs/tool-conventions.md`（01）: 変更履歴を持つツールの版上げの手順
- `maintenance/docs/tool-companion-skills.md`（02）: 「frontmatter は足さない」を改め、FB の形式と対応済みの付け方を書く
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（02）: 見つけた問題を直した後に `fb resolve` する
- `workflow/agentflow/AGENTS.md`（06）: ブランチ接頭辞・`--require-verify`・run の結び付け

## 進め方

- **実行主体**: メインが順に進める。06 は別サブモジュールで独立しているので、サブエージェントに任せてもよい。
- **TODO化**: 各ステップの「進め方」の項目を 1 TODO（1 コミット）にする。
- `tools`・`workflow`・`agent-compat` はサブモジュール。中でコミットしてからアンブレラでポインタを更新する。[precommit-followups](../precommit-followups/00-overview.md) が同じ pre-commit を触るので、`uv.lock` が作業ツリーに残ったら、その時点の `committing` スキルの手順に従う。push はユーザーの指示があるまでしない。
