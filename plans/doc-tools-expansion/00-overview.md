---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-move-mermaid.md](01-move-mermaid.md) — writing-mermaid-diagrams を topics から doc-tools へ移動
- [x] [02-research-outputs.md](02-research-outputs.md) — Marp の出力形式（PDF・HTML・編集できる pptx）と textlint の事前調査
- [x] [03-import-marp-deck.md](03-import-marp-deck.md) — temp/marp-deck を一般化して取り込み、出力形式を広げる
- [x] [04-ja-proofreading.md](04-ja-proofreading.md) — 日本語文書の機械校正スキル（textlint）を新規作成
- [ ] [05-doc-tools-readme.md](05-doc-tools-readme.md) — doc-tools の README・plugin.json を 4 責務で整理

# doc-tools 拡充 実装プラン - 概要

提案の採否は [rough/01-proposals.md](rough/01-proposals.md) の「判断」欄（2026-12-21 決定）。

## 要件

- `skills/plugins/topics/skills/writing-mermaid-diagrams` を `skills/plugins/doc-tools/skills/` へ移す。存在しない `artifact-diagramming` スキルへの言及を消す。
- `temp/marp-deck` をこのリポジトリのスキルとして取り込む。元リポジトリ固有の前提（`reading/`・`workspace/`・design-practice、Windows の Edge パス）と「anthropic-skills:pptx より優先する」の記述は外す。PDF・HTML・編集できる pptx の出力にも対応する（編集できる pptx は Step 02 の結果、LibreOffice が要り WSL で未確認のため「実験的で未対応」と一行だけ書く）。
- 日本語文書の機械校正スキル（textlint）を doc-tools に足す。
- doc-tools を「読む / 描く / 見せる / 整える」の 4 責務で整理する（読む: doc-transcription、描く: writing-mermaid-diagrams、見せる: marp-deck、整える: ja-proofreading）。`temp/design-practice` は取り込まない。

## 実装ステップ

1. [01-move-mermaid.md](01-move-mermaid.md) — スキルの移動と、参照・生成物・volatility の付け替え
2. [02-research-outputs.md](02-research-outputs.md) — Marp の各出力の前提と制約、textlint の実行方法・プリセットの調査
3. [03-import-marp-deck.md](03-import-marp-deck.md) — marp-deck の一般化・取り込み・出力の拡張。Mermaid の描画手順は writing-mermaid-diagrams へ移す
4. [04-ja-proofreading.md](04-ja-proofreading.md) — 校正スキルの新規作成
5. [05-doc-tools-readme.md](05-doc-tools-readme.md) — README の責務表、plugin.json の description・version

順序: 01 → 03（03 は移動後の writing-mermaid-diagrams を書き換える）、02 → 03・04（調査結果を前提に書く）、05 は最後。

## 主要な決定事項

| 決定                                                                                                                                                                                                           | 理由                                                                                                                                                                |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| スキル名 `writing-mermaid-diagrams` は変えない（パスだけ移す）                                                                                                                                                 | 名前で参照している所（`requires_skills`・カタログ・`skill-tools.example.yaml`）を壊さない                                                                           |
| doc-tools はプラグインを分割せず、README で「読む / 描く / 見せる / 整える」に区分する（A1。整える は B1 採用で追加）                                                                                          | スキル数が 4 で、分割は登録の手間だけが増える                                                                                                                       |
| Mermaid の SVG/PNG 化と構文検証は writing-mermaid-diagrams が持ち、marp-deck は参照するだけ（A2）                                                                                                              | 描画は「図」の責務。README 用の図の検証にも使える                                                                                                                   |
| ブラウザは CLI のフラグ（marp-cli `--browser-path`、mermaid-cli `-p` の `executablePath`）で OS ごとに指定し、Windows 絶対パスの設定ファイルは同梱しない（A3。Step 02 で環境変数から変更）                     | WSL・Linux で動かない                                                                                                                                               |
| marp-deck の出力先は「元資料の隣の `deliverables/<資料名>/`、特定できなければ聞く」（A4）                                                                                                                      | 元リポジトリのフォルダ構造に依存しない                                                                                                                              |
| design-practice は取り込まない                                                                                                                                                                                 | ユーザー判断。文書処理ではない学習ループのため（A5）                                                                                                                |
| 外部 CLI は `tools/` の CLI にしない。marp-cli・mermaid-cli は `pnpm dlx` で都度実行し、textlint は workspace の外の使い捨てフォルダに `pnpm add` して実行する（Step 02: `pnpm dlx` ではプリセットを読めない） | [置き場所の判定基準](../../maintenance/docs/repo-layout.md#置き場所の判定基準)の「CLI を任意で使うだけ」に当たり、汎用スキル側に置ける                              |
| 取り込み・新規のスキルは `status: experimental`・`version: 1.0.0` から始める                                                                                                                                   | 元リポジトリの版数は引き継がない                                                                                                                                    |
| コマンド例では環境変数の前置・`export`・`cd … &&` を使わず、ブラウザはフラグ、入出力はパスで渡す（Step 02 で変更）                                                                                             | 許可ルールは既知の安全な変数以外の前置代入や複合コマンドに一致せず、別呼び出しの `export` は引き継がれない（[Step 02 の調査結果](02-research-outputs.md#調査結果)） |
| 新しいスキルの description は英語で書き、日本語のトリガー語を添える（doc-transcription と同じ形）                                                                                                              | [writing-skill](../../skills/plugins/cc-knowledge/skills/writing-skill/) の規約と同じプラグイン内の統一                                                             |
| volatility は marp-deck・ja-proofreading とも doc-tools の prefix（`medium`）のまま。writing-mermaid-diagrams の `low` の override は Step 03 で外す                                                           | CLI のフラグ・プリセットに依存する手順を持つため                                                                                                                    |
| 見送り: A6（docx/xlsx 抽出）、B2（pandoc）、B4（発表原稿連携）、B5（imagegen 参照）、B6、B7                                                                                                                    | ユーザー判断（推奨度どおり）                                                                                                                                        |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/`（移動先）
- `skills/plugins/doc-tools/skills/marp-deck/`（`SKILL.md`・`outline-template.md`・`README.md`）
- `skills/plugins/doc-tools/skills/ja-proofreading/`（`SKILL.md`・`README.md`・設定ファイルの雛形）
- `plans/doc-tools-expansion/progress/02-research-results.md`

### 変更

- `skills/plugins/topics/.claude-plugin/plugin.json`・`skills/plugins/doc-tools/.claude-plugin/plugin.json`・`skills/plugins/doc-tools/README.md`
- `maintenance/skill-risk/volatility.yaml`（アンブレラ）
- 生成物（lefthook が再生成。手で直さない）: 各 `CATALOG.md`、`.claude-plugin/skill-catalog.json`、`.claude-plugin/marketplace.json`、`skills/README.md` の `skills-plugin-index` 節

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`（Step 05, 必要な場合のみ）: doc-tools を「スクリプト同梱の汎用スキル」の例に挙げている箇所が、スクリプトを持たないスキルが増えても不正確にならないか確認する。
- `registry/device-setup.yaml`: 新しいスキルは `requires_env` もローカル設定も持たない想定なので触らない。調査で必要になったら Step 03・04 で追記する。

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO。各ステップの最後に `skills/` サブモジュール内でコミット → アンブレラでポインタ（と `volatility.yaml`）を更新する 2 段階を置く（[committing](../../maintenance/plugin/skills/committing/SKILL.md)）。
- `temp/marp-deck`・`temp/design-practice` は消さない（gitignore 済みの一時置き場で、消すかはユーザーが決める）。
- 新しいスキルは skills-site に自動で公開される。取り込み元の固有パス・固有名が残っていないことを各ステップの完了条件にする。
- 完了時、端末ごとの `skill-tools.yaml`（gitignore）で writing-mermaid-diagrams を旧パスで `install_skills` に書いていれば直す必要があることをユーザーに伝える。
