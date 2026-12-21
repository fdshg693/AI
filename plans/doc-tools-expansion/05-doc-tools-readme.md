---
type: Plan Step
status: implementing-done
---

# Step 05: doc-tools の README・plugin.json を整理

## やること

doc-tools の README に「読む（doc-transcription）/ 描く（writing-mermaid-diagrams）/ 見せる（marp-deck）/ 整える（ja-proofreading）」の責務表を置き、各スキルの入出力と前提（uv・pnpm・ブラウザ）を一覧にする。plugin.json の description と version を更新する。

## 読むべきファイル

- [skills/plugins/doc-tools/README.md](../../skills/plugins/doc-tools/README.md)・[.claude-plugin/plugin.json](../../skills/plugins/doc-tools/.claude-plugin/plugin.json) — 現状は「スクリプトを同梱した文書処理（旧 my-tools-no-install）」の説明だけ
- [maintenance/docs/repo-layout.md](../../maintenance/docs/repo-layout.md) の 37 行目付近 — doc-tools を「スクリプト同梱の汎用スキル」の例に挙げている。marp-deck・writing-mermaid-diagrams・ja-proofreading はスクリプトを同梱しないので、例示として不正確にならないか

## 触るファイル

- `skills/plugins/doc-tools/README.md` — 責務表、取り込んだスキルへのリンク
- `skills/plugins/doc-tools/.claude-plugin/plugin.json` — description を「文書の抽出・図・スライド作成・日本語校正」に、version を `0.2.0` に
- `maintenance/docs/repo-layout.md`（必要なら）— 例示を `doc-tools の doc-transcription` のようにスキル単位にする

## 決定事項

- README の「旧 `my-tools-no-install` のうち文書処理の部分」「tools/ のインストール不要」は doc-transcription の説明に移し、プラグイン全体の説明にはしない。
- `marketplace.json` と `skills/README.md` の `skills-plugin-index` 節は plugin.json から生成されるので手で直さない。
- writing-mermaid-diagrams の `requires_skills: web-lookup, tav-cli` は任意依存のまま残す（tav-cli は tools 付属だが、無くても本文の静的な記述で動く）。README では「tools/ のインストール不要」はプラグイン全体ではなく doc-transcription の説明として書く。

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`（上記、必要な場合のみ）。

## 進め方

- メインエージェントが直接進める。最後に `uv run plans/lint_plans.py plans` とスキル関連の検査を通し、完了記録を書く。
