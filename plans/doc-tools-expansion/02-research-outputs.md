---
type: Plan Step
status: implementing-done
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

詳細・検証ログは [progress/02-research-results.md](progress/02-research-results.md)（2026-12-21、WSL2、marp-cli 4.5.1・mermaid-cli 12.2.0・textlint 16.1.4）。

- **marp-cli**: HTML とノート（`--notes`）はブラウザ不要。PDF・pptx・PNG はブラウザが要る。ブラウザは `--browser-path`（環境変数なら `BROWSER_PATH`／`CHROME_PATH`）で指定し、WSL からは Windows 側の Edge（`/mnt/c/.../msedge.exe`）でも Linux 側の Chrome でも変換できた。pptx は発表者ノート付き。PDF は `--pdf-notes` でノートを注釈に。画像は slides.md 基準で解決されるので `cd` は不要
- **`--pptx-editable`**: ブラウザ + LibreOffice Impress が要り、発表者ノート非対応・再現性が低い。この端末では LibreOffice が無く失敗（`soffice binary could not be found`）→ 手順には載せず「実験的で未対応」と一行
- **`--allow-local-files`**: 付けないとローカルの SVG が描画されない。信頼できる Markdown だけに使う
- **mermaid-cli**: ブラウザは `-p <json>` の `executablePath`（または `PUPPETEER_EXECUTABLE_PATH`）。指定しないと同梱ブラウザが無く失敗。WSL から Windows 側の Edge は起動できない（Code 21）ので、WSL では Linux 側に Chrome/Chromium が要る。pnpm 11 は build script を既定で走らせないので `--allow-build`・`PUPPETEER_SKIP_DOWNLOAD` は不要。構文検証専用のオプションは無く、構文エラーは終了コード 1 と `Parse error on line N`
- **許可ルール**: `Bash(pnpm dlx *)` は既知の安全な変数以外の前置代入や `cd … &&` に一致しない。別呼び出しの `export` は Bash ツールで引き継がれない → 環境変数も `cd` も使わず、フラグとパスで渡す
- **textlint**: `pnpm dlx` ではプリセットを読めず失敗（`Failed to load packages`）。workspace の外のフォルダに `pnpm add textlint textlint-rule-preset-ja-technical-writing` し、`<dir>/node_modules/.bin/textlint --rules-base-directory <dir>/node_modules` で動いた。workspace の中で `pnpm add` するとルートの lockfile が書き換わる。frontmatter とコードブロックは校正されない。`--fix` で直せるのは誤用・冗長表現・句点・半角カナ・NFD・ゼロ幅スペース・jtf-style の一部。外す候補は `sentence-length`・`max-kanji-continuous-len`

## 実行中に判明した変更

- 「環境変数は前の行で export、`cd` で連結しない」は許可ルールの仕様上成り立たないため、「環境変数も `cd` も使わずフラグとパスで渡す」に変更（00-overview・03 に反映）。textlint は `pnpm dlx` で動かないため、04 の実行方法を変更。

## 進め方

- **実行主体**: Web 調査はメインエージェントが `web-lookup` スキルで行う（要約を後続ステップの前提にするため）。WSL で実際に `pnpm dlx` を動かして挙動を確かめてよい（出力は `temp/` に置く）。
- **TODO化**: ステップ全体で 1 項目。要約を書き、Step 03・04 の本文を更新してから完了にする。
