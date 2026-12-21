---
type: Plan Step
status: implementing-done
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
- **ブラウザ**: `puppeteer.json` は同梱しない。marp-cli は自動探索（chrome → edge → firefox）に任せ、見つからなければ `--browser-path <実行ファイル>` を付ける例を OS 別に書く（WSL からは Windows 側の Edge `/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe` も使える）。mermaid-cli は `-p <json>`（`{"executablePath": "…"}`）を資料フォルダか一時フォルダに作って渡す。**WSL から Windows 側の Edge は mermaid-cli では起動できない**ので、WSL では Linux 側に Chrome/Chromium を入れるよう書く。環境変数（`BROWSER_PATH`・`PUPPETEER_EXECUTABLE_PATH`）はシェルで常設する人向けに一行だけ触れる。
- **編集できる pptx**: Step 02 で確認できなかった（LibreOffice が要る、発表者ノート非対応、再現性が低い）ので手順には載せず、「`--pptx-editable` は実験的で未対応」と一行だけ書く。outline-template の `output` にも `pptx-editable` は入れない。
- `allowed-tools: Bash(pnpm dlx *)` は残す。コマンド例は環境変数の前置・`cd … &&` を使わず、リポジトリのどこからでも動くようにパスで書く（画像パスは slides.md 基準で解決されるので `cd` 不要と確認済み）。`--allow-build=puppeteer` と `PUPPETEER_SKIP_DOWNLOAD` は付けない（pnpm 11 は build script を既定で走らせない）。`meta.requires_install` は `pnpm, Chromium系ブラウザ`。`meta.requires_skills` は `writing-mermaid-diagrams`。
- `--allow-local-files` は、信頼できない slides.md には使わない旨を一行残す。
- 確認用 PNG の出力先は資料フォルダ内の `temp-preview/` のまま（確認後に消す）。`--images png -o temp-preview/slide.png` は `slide.001.png` … を出す。
- 出力形式ごとの前提: HTML はブラウザ不要（そのままブラウザで発表、ローカル画像は相対パスで参照）、PDF・pptx・PNG はブラウザが要る。pptx はノート付き、PDF のノートは `--pdf-notes`。
- writing-mermaid-diagrams の構文検証は「描画して終了コードを見る」（構文エラーは終了コード 1 と `Parse error on line N`、出力なし）。検証専用のオプションは無い。

## ルール更新ポイント

- なし（スキル本文で完結）。

## 進め方

- **実行主体**: メインエージェントが直接進める。
- **TODO化**: (1) writing-mermaid-diagrams に描画手順、(2) marp-deck 本体、(3) 小さな OUTLINE.md → slides.md を 1 組作り、WSL 上で pptx・PDF・HTMLまで変換できるかを実際に確認（出力は `temp/`、コミットしない）、(4) `skills/` でコミット → アンブレラで `volatility.yaml` とポインタを更新。

## 実行中に判明した変更

- marp-cli は標準入力が端末でないと標準入力の Markdown を待ち、Bash ツールでは止まる。marp-deck の全コマンドに `--no-stdin` を付けた（SKILL.md・README.md）。詳細は [progress/03-implementation-notes.md](progress/03-implementation-notes.md)。
- writing-mermaid-diagrams の description に「mermaid-cli で SVG/PNG 化・構文検証するとき」を足し、版は 1.2.0 にした（手順の追加のため minor を上げた）。
