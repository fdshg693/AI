---
type: Plan Step
status: implementing-done
---

# Step4: Step2・3 で分かったことをスキルへ戻す

## やること

- Step2・3 の progress を読み、`upstream-docs-sync` の SKILL.md・README.md・`targets.toml` を直す。
  - モデルの割り当て（手順 4〜6）の見直し。
  - 手順の抜け・曖昧さ（起動元が迷った箇所）。
  - `codex-cli`・`copilot-cli`・`claude-code` の `hint`/`volatile` に誤検出・取りこぼしがあれば直す。
- Step2 で出た候補（詳細は [progress/02-pilot-codex-cli.md](progress/02-pilot-codex-cli.md)「Step4 へ渡す観察」）:
  - 手順 5 の 1 段階目に「`skills_dir` を語句で `rg -l` して本文だけの言及も候補に足す」を書く。
  - 手順 5 の出力形式に「条件付き（要確認）」の区分を足し、それを sonnet の読み直しに回す。
  - 特定役が上流の一次情報（`<cli> --help`・設定スキーマ）を確かめてよいと明記するか決める。
  - CLI のフラグ値の変化を SDK の型・設定キーへそのまま広げない旨を、制約か `codex-cli` の `hint` に入れる。
- Step3 で出た候補（詳細は [progress/03-verify-bundling.md](progress/03-verify-bundling.md)）:
  - 手順 4 は `haiku` のままでよい（意味のある取りこぼしは約 5%）。モデルは上げない。
  - 手順 4 の指示に「同じフラグ・設定の説明文の意味の変化（併用条件・挙動の言い回し）も挙げる」「使い方の表記だけの変更（`[=x]` → `[<x>]`）は挙げない」を足す。取りこぼした 2 件はどちらも説明文の変化だった。
  - `refresh_and_diff.py` の「largest N」から `Oversize` の片を除く（今は llms-full.txt の片で埋まり、束に入る llms.txt の差分が見えない）。
- 実際の取得を伴う Step5 より前に直すのは、直す前の手順で state を進めると、その差分をやり直せないため。

## 読むべきファイル

- `progress/02-pilot-codex-cli.md`・`progress/03-verify-bundling.md`
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`・`README.md`・`targets.toml`

## 触るファイル

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（変更。`meta.version` を上げる）
- `maintenance/plugin/skills/upstream-docs-sync/README.md`（変更）
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`（「largest N」の一覧から `Oversize` を除く）
- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（必要なときだけ）

## 決定事項

- 直すことが無ければ、このステップは「変更なし」と progress に書いて終える。
- `maintenance/skill-risk/dogfood.yaml` への記録は Step6 でまとめて 1 回にする（途中の判定を台帳に残さない）。

## ルール更新ポイント

- `upstream-docs-sync/README.md` の「保守時の原則」: モデル割り当ての見直し結果とその根拠。

## 進め方

- **実行主体**: メイン。
- **TODO化**: SKILL.md・README.md・targets.toml の変更で 1 TODO、1 コミット。

## 計画との差分

- 差分なし。候補はすべて反映し、`targets.toml` は `codex-cli` の `hint` だけを変えた（`copilot-cli`・`claude-code` の `hint`/`volatile` に誤検出・取りこぼしは無かった）。詳細は [progress/04-feedback-to-skill.md](progress/04-feedback-to-skill.md)。
