# Step 02 調査: 詳細結果メモ

[../02-research-outputs.md](../02-research-outputs.md) の実行で得た詳細。要約と後続ステップへの反映は各プラン本文を正とし、ここは根拠の参照元として残す。検証は 2026-12-21、WSL2（Ubuntu 24.04）、pnpm 11.15.0、Node 26.5.0。WSL 側に `/usr/bin/google-chrome` あり、LibreOffice なし。検証ファイルは `temp/doc-tools-research/`（コミットしない）。

## 読んだページ・ソース

- https://github.com/marp-team/marp-cli （README。v4.5.1 時点）
- marp-cli のソース `src/config.ts`（`BROWSER_PATH`）、`src/browser/finders/chrome.ts`（`CHROME_PATH`、WSL 判定）、`src/browser/finders/edge.ts`（WSL2 は mirrored ネットワークのときだけ Windows 側の Edge を自動探索）、`src/soffice/finder.ts`（`SOFFICE_PATH`）
- https://github.com/mermaid-js/mermaid-cli （README、`docs/already-installed-chromium.md`、`docs/linux-sandbox-issue.md`。v12.2.0）
- https://github.com/textlint/textlint/blob/master/docs/cli.md （textlint 16.1.4）
- https://github.com/textlint-ja/textlint-rule-preset-ja-technical-writing （v12.1.0）
- https://code.claude.com/docs/en/permissions の「Compound commands」「Wrappers」（このリポジトリの `skills/plugins/cc-knowledge/skills/claude-code-docs/output/llms-full.txt` の写し）

## marp-cli（v4.5.1）

| 出力            | コマンド                                            | ブラウザ                 | WSL で実行                                                 |
| --------------- | --------------------------------------------------- | ------------------------ | ---------------------------------------------------------- |
| HTML            | `marp slides.md -o out.html`（既定）                | 不要                     | 成功                                                       |
| PDF             | `--pdf`、`--pdf-notes` でノートを注釈に             | 要                       | 成功（Linux の Chrome、Windows の Edge とも）              |
| pptx            | `--pptx`                                            | 要                       | 成功。発表者ノートは `ppt/notesSlides/` に入る（確認済み） |
| 編集できる pptx | `--pptx --pptx-editable`（実験的）                  | 要 + LibreOffice Impress | 失敗: `LibreOffice soffice binary could not be found.`     |
| PNG             | `--images png -o dir/slide.png` → `slide.001.png` … | 要                       | 成功。日本語は表示された                                   |
| ノート          | `--notes`（txt）                                    | 不要                     | 成功                                                       |

- ブラウザの指定: `--browser chrome|edge|firefox`（既定 `auto` = chrome,edge,firefox の順）、`--browser-path <実行ファイル>`。環境変数は `BROWSER_PATH`（`CHROME_PATH` の後継）、`CHROME_PATH`、`FIREFOX_PATH`。`PUPPETEER_*` は見ない。
- WSL から Windows 側の Edge: `--browser-path "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"` で PDF 変換に成功（`DEBUG=marp-cli*` で Edge を使ったことと WSL2 検出を確認）。自動探索で Windows 側を見に行くのは WSL1 か WSL2 の mirrored ネットワークのときだけ。
- `--pptx-editable`: README で「ブラウザと LibreOffice Impress が必要」「複雑なテーマ（gaia など）ではエラーか不完全」「再現性が通常の pptx より低い」「**発表者ノートは非対応**」。`SOFFICE_PATH` で soffice を指定できる。この端末は sudo にパスワードが要り、LibreOffice（apt の候補 24.2.7）は入れていないので動作は未確認。
- `--allow-local-files`: ブラウザを使う変換は既定でローカルファイルを読まない。フラグなしでローカルの SVG を貼った PNG は図が抜けた（4 KB、フラグありは 8.6 KB）。README は「信頼できる Markdown だけに使う」。
- 画像パスは slides.md のある場所から解決される。リポジトリのルートから `pnpm dlx @marp-team/marp-cli temp/…/img.md --allow-local-files -o temp/…/far/s.png` で図入りで出力できた → `cd` 不要。
- テーマ: `--theme <名前|CSS>`、`--theme-set <CSS かフォルダ> -- <md>`（`theme` ディレクティブで選ぶ）。

## mermaid-cli（v12.2.0、puppeteer-core 25.19.0）

- ブラウザの指定は `-p/--puppeteerConfigFile <json>` の `executablePath`、または環境変数 `PUPPETEER_EXECUTABLE_PATH`。どちらも Linux の Chrome で成功。
- 指定しないと `Could not find chrome-headless-shell (ver. 158.0.8127.88)` で失敗する（puppeteer 同梱ブラウザは入っていない）。
- WSL から Windows 側の Edge（`PUPPETEER_EXECUTABLE_PATH=/mnt/c/.../msedge.exe`）は `Failed to launch the browser process: Code: 21` で**失敗**。WSL では Linux 側に Chrome/Chromium を入れる必要がある。
- ダウンロード: pnpm 11 は依存の build script を既定で実行しないので、`--allow-build=puppeteer` を付けなければ puppeteer の postinstall（ブラウザのダウンロード）は走らない。`--allow-build` を付けた初回は `PUPPETEER_SKIP_DOWNLOAD=1` で「Skipping downloading browsers」と出た。→ `--allow-build` も `PUPPETEER_SKIP_DOWNLOAD` も付けない書き方でよい。
- 構文検証: 描画せずに検証するオプションは無い。構文エラーでは `Error: Parse error on line N: Expecting …` を出して終了コード 1、出力ファイルは作られない → 「描画して終了コードを見る」で検証になる（ブラウザは要る）。
- Linux で root 実行やサンドボックス不可の環境では `{"args": ["--no-sandbox"]}` が要る（公式 docs）。今回の WSL（一般ユーザー）では不要だった。

## Claude Code の許可ルール

- 環境変数の前置: 「既知の安全な変数」の代入だけ剥がして照合する。それ以外の変数（`PUPPETEER_*` など）を前に付けると `Bash(pnpm dlx *)` の allow に一致しない。
- `export X=… ` を同じコマンドに改行・`;`・`&&` で続けると複合コマンドになり、`export` 側にも許可が要る。別の Bash 呼び出しで `export` しても、Bash ツールはシェルの状態（環境変数）を引き継がない。→ 「前の行で export」は解決にならない。
- `cd … && pnpm dlx …` は複合コマンドで、`cd` 側も許可が要る。
- 結論: 環境変数も `cd` も使わず、ブラウザは CLI のフラグ（marp `--browser-path`、mermaid-cli `-p`）で渡し、入出力はパスで指定する。どちらも上記で動作確認済み。

## textlint（16.1.4）と ja-technical-writing（12.1.0）

- `pnpm dlx --package textlint --package textlint-rule-preset-ja-technical-writing textlint --preset preset-ja-technical-writing t.md` は `Failed to load packages` で**失敗**。textlint はプリセットをカレントディレクトリ基準で探す（`--rules-base-directory` で変えられるが、dlx の展開先は不定）。
- 代わりに、使い捨てのフォルダに `pnpm add textlint textlint-rule-preset-ja-technical-writing` し、`<dir>/node_modules/.bin/textlint --rules-base-directory <dir>/node_modules …` で実行して成功。
- **落とし穴**: pnpm workspace の中（このリポジトリの `temp/` 配下）で `pnpm add` すると、そのフォルダが workspace の一員として扱われ、ルートの `pnpm-lock.yaml` に 2,400 行余りが追記された（`git checkout` で戻した）。workspace の外（OS の一時フォルダなど）に置くか `--ignore-workspace` を付ける。外のフォルダで成功を確認した。
- 設定なしで動かす: `--preset preset-ja-technical-writing --no-textlintrc`。設定ファイルの最小形:

  ```json
  {
    "rules": {
      "preset-ja-technical-writing": {
        "sentence-length": false,
        "max-kanji-continuous-len": false
      }
    }
  }
  ```

- Markdown: frontmatter とコードブロック内の文は指摘されなかった（同じ誤りを本文とコードブロックに入れて確認）。
- `--fix` で直せる規則（プリセット内の依存を `fixer.` で検索）: `ja-no-abusage`、`ja-no-mixed-period`、`ja-no-redundant-expression`、`no-hankaku-kana`、`no-nfd`、`no-zero-width-spaces`、`preset-jtf-style`（プリセット内で一部を利用）。`--fix --dry-run --format diff` で差分だけ表示できる（半角カナの修正で確認）。文体の混在・ら抜き・助詞の連続・感嘆符などは手で直す。
- 終了コード: 指摘ありは 1、`--fix` で全部直れば 0。`-f json` で機械可読。
- 規則の選定（このリポジトリの文体はである調・箇条書き主体・長めの文）: 外す候補は `sentence-length`（100 字）、`max-kanji-continuous-len`（6 字。「実装プラン概要」など複合語で出る）。`max-ten`・`no-doubled-joshi` は指摘量を見て Step 04 で判断する。`ja-spacing` 系は別パッケージ（`textlint-rule-preset-ja-spacing`）で、入れるかは Step 04 で決める。

## プラン本文への反映

- [../03-import-marp-deck.md](../03-import-marp-deck.md): 出力ごとの前提、ブラウザはフラグで渡す、WSL では mermaid-cli 用に Linux 側の Chrome が要る、`--pptx-editable` は「実験的で未対応」と一行、`--allow-build`・`PUPPETEER_SKIP_DOWNLOAD` を外す。
- [../04-ja-proofreading.md](../04-ja-proofreading.md): `pnpm dlx` を使わず workspace の外のフォルダに `pnpm add` して実行する、`allowed-tools` の変更、fix できる規則、外す規則の候補。
- [../00-overview.md](../00-overview.md): 「環境変数は前の行で export、`cd` で連結しない」の決定を「環境変数も `cd` も使わない」に変更。
