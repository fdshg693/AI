---
type: Plan Step
status: implementing-done
---

# Step 6: 同伴スキル・文書の更新と FB の削除

## やること

- 利用者向けの同伴スキル `agentflow-cli` に、Step2・4・5 で利用者から見える変化（ワークフローのテーブルは使うものだけでよい、extra の欠落の案内、`--fix-final-verify`）と、Step3 の copilot_cli の制約を反映し、`meta.version` を上げる。
- アンブレラでサブモジュール `workflow` のポインタを更新する。
- `tools/skill-tools/fb/` の FB 7 件を削除する（空になった `fb/skills/*`・`fb/tools/*` のフォルダも消す）。
- 完了記録（`progress/`）を書き、プランを後片付けする。

## 読むべきファイル・実行推奨Grep

**同伴スキルの記述を確認するため（優先度: 高）**

- 読む: `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md` と同フォルダの参照ファイル — 「3 ワークフローとも必須」・`--require-verify`・copilot_cli の記述
- Grep: `require-verify\|todo_detail_runner\|copilot_cli` を `workflow/_plugin` で

**手順を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — ツール変更時の影響範囲（同伴スキル・カタログの再生成）
- 読む: `plans/guides/plan-execution.md` の「完了後の後片付け」

## 触るファイル

### 変更

- `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`（と参照ファイル）
- アンブレラの `workflow`（サブモジュールのポインタ）

### 削除

- `tools/skill-tools/fb/tools/agentflow/*.md`（6 件）、`tools/skill-tools/fb/skills/alpha/20260913-123456-fb.md`

## 決定事項・注意点／落とし穴

| 決定                                            | 理由                                         |
| ----------------------------------------------- | -------------------------------------------- |
| FB は `skill-tools fb resolve` ではなく削除する | ユーザーの指示（完了時にまとめて消してよい） |

- 注意: `20261215-155230-fb.md` は frontmatter を持たない（空の title・id）。消すだけなので影響は無いが、`skill-tools fb list` で件数を数えると 1 件ずれることがある。削除の確認は `find` で行う。
- 注意: FB の削除は全ステップの完了後に行う（途中で消すと、元の報告の詳細を参照できなくなる）。
- 注意: `fb/` 配下の空フォルダ（`fb/skills/agentflow-cli` など）は別の FB の置き場として作られたもので、他のエージェントが同時に書き込んでいる可能性がある。削除前に中身が増えていないか確認し、このプランの対象外のファイルは消さない。

## ルール更新ポイント

- なし（ルールの更新は各ステップで行う）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「同伴スキルの更新」「ポインタ更新」「FB 削除と完了記録」の 3 項目。
