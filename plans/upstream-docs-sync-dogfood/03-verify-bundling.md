---
type: Plan Step
status: implementing-done
---

# Step3: 束ね・分割と Haiku の要約の質を scratch で確かめる

## やること

- 本物の state と diff フォルダを触らずに、件数の多い差分（`copilot-cli` の glob）と大きい差分（`claude-code` の llms.txt / llms-full.txt）を scratch に作り、手順 4（要約）だけを Haiku で回す。
  - 作り方は Step1 と同じ（[progress/01-implementation-notes.md](progress/01-implementation-notes.md)）。`refresh_and_diff.py` を import し、`skill_dir` と `DIFF_DIR_RELATIVE` を差し替え、古い版の出力（`skills/` の `git show <rev>:<path>`）を scratch の state に置いて `run_target(..., fetch=False)` を呼ぶ。
  - `claude-code` は llms-full.txt が `Oversize` になる想定。手順 4 の「`Oversize` はユーザーに確認」が起動元で正しく止まるかも見る。llms.txt の束だけを要約に回す。
- 要約の質を確かめる。起動元が差分を部分的に確かめ（`grep` で `+`/`-` 行のフラグ名・URL・見出しを数える程度）、要約に出てこないものを数える。
- 手順 5・6（影響スキルの特定・編集）はしない。スキルは更新しない。
- 結果を `progress/03-verify-bundling.md` に書く（束・片の数、起動したサブエージェント数、取りこぼしの例）。

## 読むべきファイル

- [progress/01-implementation-notes.md](progress/01-implementation-notes.md)（検証用の差分の作り方）
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` の `run_target`
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md` の手順 4

## 触るファイル

- scratch・`temp/upstream-docs-sync-selftest/`（一時。終わったら消す）
- `plans/upstream-docs-sync-dogfood/progress/03-verify-bundling.md`（新規）

## 決定事項

- 検証用の差分は本物の state を経由させない。`maintenance/plugin/skills/upstream-docs-sync/state/` と `temp/upstream-docs-sync/diff/` を変えていないことを終わりに `git status` と `ls` で確かめる。
- 要約の取りこぼしが目立つ（目安: 確かめたフラグ・URL の 1 割超）ときは、手順 4 のモデルを `sonnet` に上げる案を Step4 に持ち越す。このステップでは SKILL.md を変えない。

## ルール更新ポイント

- なし（Step4 で反映する）。

## 進め方

- **実行主体**: メイン。要約役だけ Haiku のサブエージェント。
- **TODO化**: `copilot-cli` の検証、`claude-code` の検証、後片付けの 3 TODO。コミットは progress だけ。

## 計画との差分

- glob の出力を「追加」として出すため、古い版に無いファイルは空のスナップショットを state に置いた（作り方のみ）。結果は [progress/03-verify-bundling.md](progress/03-verify-bundling.md)。
