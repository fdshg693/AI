---
type: Plan Step
status: ready
---

# Step4: Step2・3 で分かったことをスキルへ戻す

## やること

- Step2・3 の progress を読み、`upstream-docs-sync` の SKILL.md・README.md・`targets.toml` を直す。
  - モデルの割り当て（手順 4〜6）の見直し。
  - 手順の抜け・曖昧さ（起動元が迷った箇所）。
  - `codex-cli`・`copilot-cli`・`claude-code` の `hint`/`volatile` に誤検出・取りこぼしがあれば直す。
- 実際の取得を伴う Step5 より前に直すのは、直す前の手順で state を進めると、その差分をやり直せないため。

## 読むべきファイル

- `progress/02-pilot-codex-cli.md`・`progress/03-verify-bundling.md`
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`・`README.md`・`targets.toml`

## 触るファイル

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（変更。`meta.version` を上げる）
- `maintenance/plugin/skills/upstream-docs-sync/README.md`（変更）
- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（必要なときだけ）

## 決定事項

- 直すことが無ければ、このステップは「変更なし」と progress に書いて終える。
- `maintenance/skill-risk/dogfood.yaml` への記録は Step6 でまとめて 1 回にする（途中の判定を台帳に残さない）。

## ルール更新ポイント

- `upstream-docs-sync/README.md` の「保守時の原則」: モデル割り当ての見直し結果とその根拠。

## 進め方

- **実行主体**: メイン。
- **TODO化**: SKILL.md・README.md・targets.toml の変更で 1 TODO、1 コミット。
