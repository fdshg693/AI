---
type: Plan Step
status: ready
---

# Step 04: 正式版のガイド・記入例・lint を作る

## やること

ドッグフードで確かめた運用を `core/oss-notes/` に移し、選び方ガイドへ登録する。

1. `scaffold_template.py` で雛形を生成し、場面別ガイド（記録する・作業する・振り返る、を仮の場面とする）を書く。
2. `references/` に導入先と同じ配置で記入例を置く。
3. lint のテスト（最小構成と記入例の成功、不正な構成の失敗）を先に書き、`lint_oss_notes.py` を実装する。
4. README に対象、前提と限界、コピー対象、必須置換、ルートの指示ファイルへの参照の追加、導入直後の検査を書く。
5. [core/README.md](../../core/README.md) の「場面から選ぶ」と系統表に登録し、関係する既存テンプレートの「使わない場面」列と「系統をまたぐ使い分け」を見直す。

合格条件：`TODO:` が残らず、lint が記入例で成功し、不正な構成で `path:line: message` と非0終了を返す。

## 読むべきファイル

- [.claude/skills/template-create/SKILL.md](../../.claude/skills/template-create/SKILL.md) の Step 4 — 各ファイルに求められる内容。
- [core/decisions/lint_decisions.py](../../core/decisions/lint_decisions.py) — 状態値と相互参照を検査する lint の書き方。
- [core/decisions/README.md](../../core/decisions/README.md) — README の節構成。
- [.claude/skills/template-review/SKILL.md](../../.claude/skills/template-review/SKILL.md) — 評価基準。

## 触るファイル

- `core/oss-notes/AGENTS.md`、`CLAUDE.md`、`README.md`（新規）
- `core/oss-notes/guides/*.md`（新規）— 1場面1ファイル。
- `core/oss-notes/references/`（新規）— 記入例。
- `core/oss-notes/lint_oss_notes.py`（新規）
- `temp/oss-notes-lint-fixtures/`（新規、コミット対象外）— 最小構成と不正な構成の入力。既存テンプレートにコミット済みのテストを置く慣習がないため、コミットする正常系は `--examples references` の実行とし、異常系は実行結果をこのファイルに記録する。
- [core/README.md](../../core/README.md)（変更）

## 決定事項

- 状態値と書式の正本はガイドの1か所に置き、lint の定数と同期する。
- lint で検査する候補は、状態値、質問と回答の確認状態と根拠の対応、学びの出典リンク、入口ファイルからの到達性。確定は Step 03 の結果による。
- 系統表は「記録系」か「学習系」のどちらに置くかを Step 02 の確認内容で決める。
- 記入例の題材は架空の OSS にする。実在の Issue 本文や第三者の発言を転記しない。
- スターターを作る場合は [starter/AGENTS.md](../../starter/AGENTS.md) に従い、`uv run starter/check_starters.py` を実行する。
- スターターは、記録が積み上がった状態の例が必要と判断した場合だけ作る。

## ルール更新ポイント

- [core/README.md](../../core/README.md) の選び方ガイドと、`core/oss-notes/README.md` の `## 前提と限界`。更新後に `uv run core/check_readmes.py` を実行する。

## 進め方

メインのエージェントが進める。ガイドと記入例、lint とテスト、README と登録、の3つの TODO に分ける。
