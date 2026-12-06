---
type: Plan Step
status: implementing-done
---

# Step2: codex-cli の既存差分で手順 4〜7 を試す（取得なし）

## やること

- 取得もスクリプト実行もせず、既存の `temp/upstream-docs-sync/diff/codex-cli/codex-cli-docs-output-help-result-yaml.diff`（約 4.5KB）を入力にして、SKILL.md の手順 4〜7 だけを通す。
  - この差分は Step1 より前に作られたので束ファイルが無い。同じフォルダに `_bundle-01.txt`（差分の絶対パス 1 行）を手で置いてから手順 4 に渡す。
- 影響ありと判断した `codex-*` スキルを更新する（手順 6）。
- 記録する: 起動したサブエージェントの数とモデル、起動元が消費したコンテキストの感触、手順 5 の候補と最終判断、手順 6 の編集が妥当だったか。記録先は `progress/02-pilot-codex-cli.md`。

## 読むべきファイル

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（手順 4〜7、制約）
- `skills/plugins/ai-tools-knowledge/skills/CATALOG.md`（手順 5 の候補）
- `maintenance/plugin/skills/committing/SKILL.md`（サブモジュール `skills/` の 2 段階コミット）

## 触るファイル

- `temp/upstream-docs-sync/diff/codex-cli/_bundle-01.txt`（新規、gitignore）
- `skills/plugins/ai-tools-knowledge/skills/codex-*/SKILL.md`・`README.md`（変更、サブモジュール。影響ありのものだけ。`meta.version` を上げる）
- `plans/upstream-docs-sync-dogfood/progress/02-pilot-codex-cli.md`（新規）

## 決定事項

- `refresh_and_diff.py` は `--no-fetch` でも走らせない（`run_target` は冒頭でその対象の `*.diff` を消して作り直すので、既存の差分が消える）。
- SKILL.md・README.md はこのステップでは直さない。気づいたことは progress に書き、Step4 でまとめて直す（1 対象の観察だけでスキルを変えない）。
- 環境差だけの差分（`agy.exe`/`agy`）や `fetched_at` だけの差分は更新理由にしない（スキルの制約どおり）。
- 注意: `temp/upstream-docs-sync/diff/` は同じ端末の別セッションと共有。始める前に、他のセッションが `codex-cli` を扱っていないか確かめる。

## ルール更新ポイント

- なし（観察は progress に書き、Step4 で反映する）。

## 進め方

- **実行主体**: メインが起動元として振る舞い、要約・特定・編集は SKILL.md のモデル指定どおりサブエージェント。メインは差分ファイルを直接読まない。
- **TODO化**: 手順 4〜7 を 1 TODO、コミット（サブモジュール → アンブレラ）を 1 TODO。
- **次へ進む条件**: 手順 4〜7 が最後まで通り、手順 5・6 の判断に大きな誤りが無い。誤りがあれば Step3 に進まず、ユーザーと SKILL.md の直し方を決める。
