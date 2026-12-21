---
type: Rough Plan
status: promoted
---

# doc-tools 拡充 ― 提案一覧（2026-12-21 判断済み）

確定している依頼は「writing-mermaid-diagrams の移動」「temp/design-practice・temp/marp-deck の取り込み」の 2 つ。ここには、それ以外の**追加候補**と**責務の整理案**を並べる。判断は推奨度どおり（◎・○ を採用、△・× を見送り）。採用分は [../00-overview.md](../00-overview.md) のステップへ反映済み。

推奨度: ◎ 強く推奨 / ○ 推奨 / △ どちらでも / × 非推奨（理由付きで載せるだけ）

## A. 責務の整理（既存 doc-tools と取り込み物の統廃合・分割）

取り込み後の doc-tools は、次の責務に分けて README に表で示す想定（B1 採用により「整える」を追加し 4 責務になった）。

| 責務               | スキル                   | 入力 → 出力                   |
| ------------------ | ------------------------ | ----------------------------- |
| 読む（抽出）       | doc-transcription        | PDF / PPTX → Markdown         |
| 描く（図）         | writing-mermaid-diagrams | 要件 → Mermaid（→ SVG/PNG）   |
| 見せる（スライド） | marp-deck                | 元資料 → 構成案 → Marp → pptx |
| 整える（校正）     | ja-proofreading（B1）    | 日本語 Markdown → 指摘・修正  |

| #   | 案                                                                                                                                                                                                                                                                                                                                                           | 推奨 | 判断                                   |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---- | -------------------------------------- |
| A1  | **プラグインは分割しない。** doc-tools 1 つのまま README で 3 責務に区分する。スキル数が少なく、分けるとマーケットプレイス・ai-tools.yaml の登録だけが増えるため                                                                                                                                                                                             | ◎    | 採用                                   |
| A2  | **Mermaid の SVG/PNG 化を writing-mermaid-diagrams に寄せる。** 今は marp-deck が mermaid-cli の起動手順と `puppeteer.json` を持っている。描画・構文検証（`mmdc` が通るか）は「図」の責務なので writing-mermaid-diagrams の手順 4（実際にレンダリングして確認）に移し、marp-deck はそれを参照するだけにする。README/MD 用の図でも CLI で検証できるようになる | ◎    | 採用                                   |
| A3  | **ブラウザの指定を Windows 固定から外す。** `puppeteer.json` の Edge 絶対パス（`C:/Program Files (x86)/...`）は WSL/Linux で動かない。`PUPPETEER_EXECUTABLE_PATH` 等の環境変数、または OS 別の例を SKILL.md に書く形にする                                                                                                                                   | ◎    | 採用                                   |
| A4  | **marp-deck を元リポジトリの構造から切り離す。** `reading/<題材>/deliverables/`・`workspace/`・design-practice への依存を外し、出力先は「元資料の隣の `deliverables/<資料名>/`、特定できなければ聞く」に一般化する                                                                                                                                           | ◎    | 採用                                   |
| A5  | **design-practice は doc-tools に入れない**（→ C で置き場を決める）。中身は「お題 → 回答 → フィードバック → 追加課題」の学習ループで、文書処理ではない。`practice/`・`workspace/`・`reading/` と各 `AGENTS.md` というリポジトリ構造が前提                                                                                                                    | ○    | 採用（design-practice は取り込まない） |
| A6  | doc-transcription の対象拡大（.docx / .xlsx / .html）。案 a: 現行の自作抽出器に python-docx・openpyxl を足す。案 b: Microsoft の [MarkItDown](https://github.com/microsoft/markitdown) を uv で同梱し、抽出器を置き換える（形式は増えるが依存が重く、日本語・空白の扱いは要検証）。採用するなら調査ステップを先に置く                                        | △    | 見送り                                 |

## B. 新規スキル候補（doc-tools に追加）

| #   | 候補                                          | 中身                                                                                                                                                                             | 前提                                         | 推奨                     | 判断   |
| --- | --------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------- | ------------------------ | ------ |
| B1  | `ja-proofreading`（仮）                       | 日本語文書の機械校正。textlint + `preset-ja-technical-writing` を `pnpm dlx` で都度実行し、指摘を直す手順。このリポジトリは日本語の SKILL.md・docs が大量にあり、恩恵が大きい    | pnpm                                         | ○                        | 採用   |
| B2  | `md-export`（仮）                             | pandoc で Markdown → docx / pdf / html。提出用の Word・PDF が要るとき用。テンプレート（reference.docx）の当て方と日本語フォントの注意点                                          | pandoc（PDF なら LaTeX か wkhtmltopdf 等も） | △                        | 見送り |
| B3  | marp-deck の出力拡張                          | 新スキルにせず marp-deck に足す: PDF・HTML 出力、`--pptx-editable`（実験的・LibreOffice 必要）で「PowerPoint で編集できない」制約を緩められるかの調査、独自テーマ（CSS）の置き方 | 同上                                         | ○                        | 採用   |
| B4  | 発表原稿との連携                              | marp-deck の発表者ノートから [templates/core/spoken-script](../../../templates/core/spoken-script/) へ導線を張る（参照リンクだけ）                                               | なし                                         | △                        | 見送り |
| B5  | 画像の差し込み                                | marp-deck から `imagegen-cli`（tools 付属スキル）を「任意で使える」と参照する。必須にすると置き場所の判定基準で tools 付属扱いになるので任意に留める                             | なし                                         | △                        | 見送り |
| B6  | 他の diagram-as-code（D2・PlantUML・draw.io） | Mermaid で足りない図のため                                                                                                                                                       | 各 CLI                                       | × 需要が出るまで作らない | 見送り |
| B7  | ADR・設計書の書き方スキル                     | [templates/core/decisions](../../../templates/core/decisions/) と重複するため作らない                                                                                            | —                                            | ×                        | 見送り |

## C. design-practice の置き場

判断: **取り込まない**（C1〜C3 のいずれも採らない）。`temp/design-practice` はそのまま残す。

## 未解決だった疑問（判断済み）

- marp-deck の description にある「anthropic-skills:pptx より優先する」→ 消す。
- writing-mermaid-diagrams の「対象外」節が参照する `artifact-diagramming` スキル（このリポジトリに無い）→ 言及を削除し、無くても文が成り立つように書き直す。
