---
type: Plan Step
---

# Step 4: スキルと文書

## やること

スキルを、機能の説明ではなく日常の場面から引けるように書き直す。README と導入の文書も合わせる。

## 読むべきファイル・実行推奨Grep

**書き方を確認するため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md`、`maintenance/docs/tool-companion-skills.md`
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — 下流の確認手順

**直し漏れを防ぐため（優先度: 中）**

- Grep: `textgraph`（`docs/`・`maintenance/`・`registry/`・`tools/`）
- Grep: `textgraph (init|sync|status|files)|--baseline|\.textgraph/`

## 触るファイル

- 変更: `tools/_plugin/my-tools/skills/textgraph/SKILL.md`、同 `README.md`
- 変更: `tools/textgraph/README.md`、`tools/textgraph/pyproject.toml`（`description`）
- 変更: `docs/integrations/cli-tools.md` の「4. textgraph」
- 変更: `maintenance/plugin/skills/exploring-this-repo/SKILL.md`（`impact` の説明）

## 決定事項・注意点／落とし穴

- スキルは 1 個で、名前は `textgraph` のまま。本文は次の場面の表を中心に短くする。
  - 文書を直した → `check --changed`
  - ファイルを消す・動かす → 動かす前に `impact`、動かした後に `fix --changed`、最後に `check --changed`
  - コードや設定を変えた → `impact --changed` で、直し忘れの文書を探す
  - PR を出す・レビューする → `check --diff main...`
  - コミットで止まった → 出力の読み方と直し方
- `description` に「リンク切れ」「broken links」「移動・削除・改名」「文書の直し忘れ」を入れる。今は `check --baseline` などのオプション名が並び、日常の言葉で引けない。
- 意図的な架空リンクは、まずバッククォートで囲む。それができないときに `ignore_targets`、ファイル全体が写しなら `exclude`、の順で案内する。
- README は使い方を先頭に置き、解決順などの細かい仕様は後半へ移す。今は 1 項目が長く、日常の使い方が埋もれている。
- `CATALOG.md` などの生成物は pre-commit に任せる。

## ルール更新ポイント

- `SKILL.md` の `meta.version` を 1 つ上げる（この Step では内容が大きく変わるので 2.0.0 にする）。`exploring-this-repo` も上げる。

## 作業単位

- [ ] スキルとツールの README（`tools` のコミット）
- [ ] 導入の文書と `exploring-this-repo`（アンブレラのコミット。`tools` のポインタ更新を含む）

## 進め方

- **実行主体**: メインエージェント。書き終えたら `writing-skill` の観点で 1 回見直す。
