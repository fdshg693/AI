---
type: Plan Step
status: ready
---

# Step 02: Marp の出力形式と textlint の事前調査

## やること

Step 03（marp-deck の出力拡張）と Step 04（校正スキル）の決定事項を固めるため、外部仕様を調べる。コードは書かない。結果は「要約 + 参照 URL」を本ファイルの「調査結果」節に書き、Step 03・04 の本文へ直接反映する。詳細は `progress/02-research-results.md`。

## 調査観点

- **marp-cli の出力**
  - `--pdf`・`--html`・`--pptx` の前提（どれがブラウザを要するか）とブラウザの探索方法（`CHROME_PATH`・`--browser`・`--browser-path` 等、現行版のオプション名）
  - `--pptx-editable`（実験的）の前提（LibreOffice の要否・版）、制約（崩れるもの）、WSL で動くか
  - 発表者ノートが各形式でどう出るか（pptx のノート、PDF の `--pdf-notes`）
  - `--allow-local-files` の意味と注意点
  - 確認用 PNG（`--images png`）と `--html` がそれぞれブラウザを要するか
  - 独自テーマ（CSS）の指定方法（`--theme`・`--theme-set`）
- **mermaid-cli**
  - ブラウザの指定方法（`PUPPETEER_EXECUTABLE_PATH`、`-p` の puppeteer 設定）と、WSL から Windows 側の Edge を使えるか
  - 構文検証だけに使えるか（描画せずにエラーを得る方法の有無）
  - `PUPPETEER_SKIP_DOWNLOAD` を付けずに `pnpm dlx` するとブラウザを毎回ダウンロードするか
- **Claude Code の許可ルール**
  - `allowed-tools: Bash(pnpm dlx *)` が、前に環境変数を付けたコマンド（`X=1 pnpm dlx …`）や `cd … && pnpm dlx …` に一致するか。一致しなければ「事前に export、cd で連結しない」の書き方で足りるか
- **textlint**
  - `pnpm dlx` で textlint とプリセット（`textlint-rule-preset-ja-technical-writing` など）を同時に使う方法（`--package` の複数指定、`--rulesdir` 不要の書き方）。textlint がプリセットをカレントディレクトリの `node_modules` から探して見つけられない場合の代わり（`temp/` 配下に使い捨てで `pnpm add` する等）
  - 設定ファイル（`.textlintrc.json`）の最小形と、コマンドラインだけでプリセットを指定する方法
  - `--fix` で自動修正できる規則の範囲
  - Markdown のコードブロック・frontmatter の扱い
  - このリポジトリの文体に合うプリセット・規則の選定（`ja-technical-writing`・`ja-spacing`・`ja-no-mixed-period` 等）と、合わない規則（1 文の長さ・漢字の連続など）の外し方

## 調査結果

（実行時に記入）

## 進め方

- **実行主体**: Web 調査はメインエージェントが `web-lookup` スキルで行う（要約を後続ステップの前提にするため）。WSL で実際に `pnpm dlx` を動かして挙動を確かめてよい（出力は `temp/` に置く）。
- **TODO化**: ステップ全体で 1 項目。要約を書き、Step 03・04 の本文を更新してから完了にする。
