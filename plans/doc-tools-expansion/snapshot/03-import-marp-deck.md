---
type: Plan Step
status: ready
---

# Step 03: marp-deck を一般化して取り込み、出力形式を広げる

## やること

`temp/marp-deck/`（`SKILL.md`・`outline-template.md`・`puppeteer.json`）を `skills/plugins/doc-tools/skills/marp-deck/` に取り込む。2 段階の流れ（構成案 OUTLINE.md でユーザーの OK → 止まって続行を確認 → slides.md → 変換）は残し、元リポジトリ固有の前提を外す。出力を pptx だけでなく PDF・HTML・編集できる pptx に広げる。Mermaid → SVG の手順は writing-mermaid-diagrams へ移す。

## 読むべきファイル

- 取り込み元: `temp/marp-deck/SKILL.md`・`outline-template.md`・`puppeteer.json`
- 前提の調査結果: [02-research-outputs.md](02-research-outputs.md) の「調査結果」（出力ごとの前提、ブラウザの指定方法、`--pptx-editable` の採否）
- 書き方の規約
  - [skills/plugins/cc-knowledge/skills/writing-skill/](../../skills/plugins/cc-knowledge/skills/writing-skill/) — description・本文
  - [registry/meta_field.yaml](../../registry/meta_field.yaml) — `meta` の各フィールド
  - [doc-transcription/SKILL.md](../../skills/plugins/doc-tools/skills/doc-transcription/SKILL.md) — 同じプラグインの frontmatter コメントの書き方（前提・出力先・`${CLAUDE_SKILL_DIR}` が PowerShell で空になる注意）
- 移動後の `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/SKILL.md`（Step 01 後）の手順 4

## 触るファイル

- 新規 `skills/plugins/doc-tools/skills/marp-deck/SKILL.md` — 一般化した本文。出力形式の選び方（pptx: 配布・ノート付き、PDF: 配布・印刷、HTML: ブラウザで発表、編集できる pptx: PowerPoint で直したい場合）を表で
- 新規 `skills/plugins/doc-tools/skills/marp-deck/outline-template.md` — frontmatter に `output`（`pptx` / `pdf` / `html`、編集できる pptx を載せる場合は `pptx-editable`）を追加。`source` の例を一般的なものへ
- 新規 `skills/plugins/doc-tools/skills/marp-deck/README.md` — メンテナ向けの設計意図（2 段階にする理由、通常の pptx が画像埋め込みになる制約）
- 変更 `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/SKILL.md` — 手順 4 に「mermaid-cli で SVG/PNG に描画・構文検証する」を追加（コマンド例、ブラウザの指定）。frontmatter に `allowed-tools: Bash(pnpm dlx *)` を足し、`meta.requires_install` を `none` から `pnpm`（ブラウザは任意）に直す。`meta.version` を上げる
- 変更 `maintenance/skill-risk/volatility.yaml`（アンブレラ）— writing-mermaid-diagrams の `low` の override を外す（理由「not tied to a service's docs」が mermaid-cli 依存で成り立たなくなるため。prefix の `medium` に従う）

## 決定事項

- **description**: 「pptx・スライド・プレゼン資料を Markdown（Marp）から作るとき」に使う、とする。「anthropic-skills:pptx より優先する」は消す（ユーザー判断）。既存 pptx の編集・読み取りは対象外と本文に書く（読み取りは doc-transcription）。「依頼がないのに資料化を提案・実行しない」は残す。
- **出力先**: 「元資料の隣の `deliverables/<資料名>/`」を既定にし、元資料が特定できなければ聞く。
- **元リポジトリ固有の記述をすべて外す**: `reading/`・`workspace/`・design-practice に加え、本文の「元ネタは work/、WALKTHROUGH.md、ANSWER.md、scenarios/ など」と outline-template の図の欄の例（`work/03-high-level.md`）も一般的な例に置き換える。完了前に `grep` で残っていないことを確かめる（skills-site に公開されるため）。
- **ブラウザ**: `puppeteer.json` は同梱しない。mermaid-cli・marp-cli とも環境変数（名前は Step 02 の結果）でブラウザを指定する例を OS 別に書く。WSL は Windows 側の Edge を使うか Linux 側に Chrome を入れるかを分岐させる。
- **編集できる pptx**: Step 02 で WSL で動くと確認できた場合だけ手順に載せ、前提（LibreOffice）と崩れるものを書く。動かなければ「実験的で未対応」と一行だけ書く。
- `allowed-tools: Bash(pnpm dlx *)` は残す。コマンド例は環境変数を前の行で `export` し、`cd … &&` で連結しない形で書く（概要の決定事項、Step 02 の結果で調整）。`meta.requires_install` は `pnpm, Chromium系ブラウザ`（編集できる pptx を載せるなら LibreOffice も任意として本文に）。`meta.requires_skills` は `writing-mermaid-diagrams`。
- `--allow-local-files` は、信頼できない slides.md には使わない旨を一行残す。
- 確認用 PNG の出力先は資料フォルダ内の `temp-preview/` のまま（確認後に消す）。

## ルール更新ポイント

- なし（スキル本文で完結）。

## 進め方

- **実行主体**: メインエージェントが直接進める。
- **TODO化**: (1) writing-mermaid-diagrams に描画手順、(2) marp-deck 本体、(3) 小さな OUTLINE.md → slides.md を 1 組作り、WSL 上で pptx・PDF・HTML（と採用するなら編集できる pptx）まで変換できるかを実際に確認（出力は `temp/`、コミットしない）、(4) `skills/` でコミット → アンブレラで `volatility.yaml` とポインタを更新。
