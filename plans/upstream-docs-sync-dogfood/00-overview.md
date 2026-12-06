---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-context-and-model.md](01-context-and-model.md) — 出力の圧縮と、サブエージェントのモデル指定（Haiku 基本）
- [x] [02-pilot-codex-cli.md](02-pilot-codex-cli.md) — codex-cli の既存差分で手順 4〜7 を試す（取得なし）
- [x] [03-verify-bundling.md](03-verify-bundling.md) — 束ね・分割と Haiku の要約の質を scratch で確かめる（スキルは更新しない）
- [x] [04-feedback-to-skill.md](04-feedback-to-skill.md) — Step2・3 で分かったことをスキルへ戻す
- [x] [05-live-run.md](05-live-run.md) — state のある対象（claude-cli → claude-code → codex-cli）を取得ありで 1 つずつ回す（codex-cli は再取得で差分なし）
- [x] [06-baselines-and-wrapup.md](06-baselines-and-wrapup.md) — 残り 12 対象の初回実行（docs 5 対象は差分が出たがスナップショットだけ更新）、台帳への記録、完了記録

# upstream-docs-sync のドッグフードと改善 - 概要

## 要件

- `maintenance/plugin/skills/upstream-docs-sync` を実際に回し、差分が出る対象（state のある `claude-cli`・`claude-code`・`codex-cli`）の知識スキルを上流に合わせて更新する。残りの対象は baseline を作り、次回から差分が出る状態にする。
- 起動元のコンテキストを無駄に消費しないようにする。
- サブエージェントは基本的に Haiku で動かし、判断の重い段だけ上位モデルにする。

## 起票時点の調査結果（2026-12-06）

- `--list` の出力は 16 行・約 1.5KB（対象 15 件）。SKILL.md 冒頭の `!` で起動のたびに注入されるが、この大きさなら**`--list` 自体はコンテキストの問題にならない**（対象が数十件に増えたら見直す）。 問題になりうるのは取得を伴う実行（`refresh_and_diff.py <ID>`）の出力のほう:
  - 生成スクリプトの標準出力をそのまま出している（`print(result.output)`）。冗長な取得スクリプトだとそのまま載る。
  - `Diff folder` の下の差分ファイルを 1 行ずつ列挙している。`copilot-cli` は glob 出力が約 76 ファイルあり、大きな変更があると数十行並ぶ。手順 4 が「差分ファイルごとにサブエージェント 1 つ」なので、起動するサブエージェントも数十になる。
  - `claude-code` の `llms-full.txt` は約 9.8MB。変更が大きいと差分ファイル 1 つでも要約役のコンテキストに入らない。
- **Haiku は使われていない。** SKILL.md の手順 4〜6 は「`general-purpose` 等」とだけあり、`model` を指定していない（親のモデルを継ぐ）。
- `aim`/`aim2` で代わりにできるのは手順 4（差分の要約）だけ。手順 5・6 はファイル探索・編集を伴うのでエージェントが要る。この Mac には `aim`/`aim2` も API キーも無い。→ **使わないと決めた**（下の決定事項）。

## 実装ステップ

1. [01-context-and-model.md](01-context-and-model.md) — スクリプト出力の圧縮、手順 4 の束ね方と大きな差分の分割、各手順のモデル指定
2. [02-pilot-codex-cli.md](02-pilot-codex-cli.md) — 既存差分 1 つで手順 4〜7 を通す。取得しないので state を進めない
3. [03-verify-bundling.md](03-verify-bundling.md) — scratch の差分で束ね・分割と Haiku の要約の質を確かめる。本物の state・スキルは触らない
4. [04-feedback-to-skill.md](04-feedback-to-skill.md) — Step2・3 の観察を SKILL.md/README.md/targets.toml に戻す
5. [05-live-run.md](05-live-run.md) — 取得ありの本番。1 対象ずつ、終えるたびにユーザーと次へ進むか決める
6. [06-baselines-and-wrapup.md](06-baselines-and-wrapup.md) — 初回の対象の baseline 作成、README・台帳への反映、完了記録

## 主要な決定事項

| 決定                                                                                         | 理由                                                                                                                                                                               |
| -------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 改善（Step1）をドッグフード（Step2）より先にやる                                             | 指摘はすでに読みで確認できており、改善前に 15 対象を回すとコンテキストとコストをそのまま払うため                                                                                   |
| ドッグフードを 5 ステップに分け、取り返しのつかない段を後ろに置く（2026-12-06 ユーザー指摘） | 取得を伴う実行は state を進め、途中でやめた差分は次回出ない。state を触らない試し（Step2・3）→ スキルの修正（Step4）→ 本番（Step5）の順にし、本番も 1 対象ずつ止められるようにする |
| `aim`/`aim2` は使わない（2026-12-06 ユーザー決定）                                           | 置き換えられるのは手順 4 だけで、導入・API キーの前提と未導入時の切り戻しでスキルが複雑になる。Haiku サブエージェントで十分安くできる                                              |
| ドッグフードの結果は台帳 `maintenance/skill-risk/dogfood.yaml` にも記録する                  | 危うさランキングの入力になるため。`maintenance/plugin/` のスキルは `--fb` が使えないので要点は `note` に書く                                                                       |

## 変更/新規ファイル一覧

### 変更

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`
- `maintenance/plugin/skills/upstream-docs-sync/README.md`
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`
- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（Step4 で誤検出・取りこぼしがあった対象だけ）
- `maintenance/skill-risk/dogfood.yaml`（Step6。`record_dogfood.py` で書く）
- `maintenance/docs/skill-risk-maintenance.md`・`skill-improving-meta-skills.md`（説明と食い違ったときだけ。今はモデルの記述が無いので変えない見込み）
- `skills/plugins/cc-knowledge/skills/*`・`skills/plugins/ai-tools-knowledge/skills/*` のうち、Step2・5 で影響ありと判断したもの（サブモジュール `skills/`）

## ルール更新ポイント

- `maintenance/plugin/skills/upstream-docs-sync/README.md`（Step1・4・6）: モデルの使い分けと理由、`aim`/`aim2` を使わない理由（同じ検討を繰り返さないため）、ドッグフードで分かった落とし穴を「保守時の原則」等に追記する。
- `SKILL.md` を変えたら `meta.version` を上げる（`check_skill_version_bump.py`）。

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。各ステップの実行主体・粒度は各ステップファイルに書く。
- **区切り**: 1 ステップ 1 セッションを目安にし、各ステップの終わりにユーザーに結果を見せてから次へ進む。
