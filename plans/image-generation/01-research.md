---
type: Plan Step
status: implementing-done
---

# Step1: 画像生成 API と、画像を読むときのトークンの事前調査

> [00-overview.md](00-overview.md) の続き。このステップではコードは書かない。確定した前提は Step2〜5 のプラン本文へ直接反映する。

## やること

- 画像生成のプロバイダ候補を比べ、採用するプロバイダ（1〜2 個）をユーザーに確認して決める。
- 採用プロバイダの API で、CLI のオプションに出すパラメーターと、その値の範囲・制約を確定する。
- Claude が画像を読むときのトークン計算と縮小の規則、Claude Code の Read が画像をどう扱うかを確定し、Step3 のトークン推定の表の値にする。

## 調査観点・キーワード

**A. プロバイダの比較（`web-lookup` スキルの `tav`・`ctx` を使う）**

- OpenAI の画像モデル（`gpt-image-*` の最新版）: 対応サイズ・アスペクト比、`quality`（low / medium / high など）、出力形式（png / jpeg / webp）と圧縮率、透過背景、1 回で作れる枚数、編集（参照画像・マスク）、料金（1 枚あたり・トークン課金）、応答に含まれる使用量
- Google の画像モデル（Gemini の画像出力モデル、Imagen の最新版）: アスペクト比の指定、解像度の段階、参照画像による編集・複数画像の合成、料金、SynthID 透かし
- OpenRouter の画像出力モデル: chat completions の `modalities` での画像出力、指定できるパラメーターの範囲（プロバイダ固有のものが通るか）、料金の取り方。`aim` と同じキーで済むか
- 画像内の文字の描画品質、スタイルの一貫性（同じスタイル指示で複数枚を作ったときの揃い方）についての評判
- 各 API のレート制限・タイムアウトの目安（高画質で数十秒かかるか）

**B. Claude が画像を読むときのトークン（`claude-api` スキル、Anthropic の Vision のドキュメント）**

- 画像トークンの式（`幅 × 高さ / 750` 相当か）と、長辺・総画素数の上限を超えたときの自動縮小の規則
- モデル世代での違い（高解像度に対応したモデルで上限がどう変わったか）。現行の Claude 5 系の値
- 1 枚あたりのファイルサイズ・寸法の上限（超えたときにエラーになるのか、縮小されるのか）
- Token counting API で画像付きのトークン数を数えられるか（推定値の検証に使う）

**C. Claude Code の Read と画像（`claude-code-guide` サブエージェントに確認させる）**

- Read が画像を送る前に縮小・再圧縮するか、その上限値。大きすぎる画像でエラーになる条件
- 1 回の会話で読める画像の枚数・合計サイズの制限
- サブエージェントが読んだ画像は、メインのコンテキストに入らないこと（品質確認をサブエージェントに任せる方針の前提）

## 調査結果

調査日 2026-11-24。比較表・抜粋・未確認事項の詳細は [progress/01-research-results.md](progress/01-research-results.md)。

**A. プロバイダ** — ユーザーの選択で **OpenAI 直 + Gemini 直** を採用（OpenRouter は不採用）。

- OpenAI（`POST /v1/images/generations`・`/edits`、キー `OPENAI_API_KEY`）: 現行は `gpt-image-2.5-*`／`gpt-image-2.6-*`（`sunburst`＝精密な編集、`flare`＝速い生成）。`size` は `WxH` を自由指定（両辺 16 の倍数・長辺 ≤ 3840・比 1:3〜3:1・総画素 655,360〜8,294,400、2560×1440 超は experimental）か `auto`。`quality` は `low`〜`max`・`auto`、2.6 は `complexity`（low/medium/high）も。形式は png/jpeg/webp（`output_compression` 0〜100）、2.6 は svg・gif も。`background: transparent`（png/webp）。`n` 複数可。参照画像（複数）とアルファ付きマスクで編集できる。料金は画像出力 $30/1M トークン（1024² で low ≈ $0.006〜high ≈ $0.21）、応答に `usage`。最大 2 分かかる。
- Gemini（`POST /v1beta/interactions` の `response_format`、キー `GEMINI_API_KEY`）: `gemini-3.1-flash-image`（既定の推奨）・`gemini-3.1-flash-lite-image`・`gemini-3-pro-image`・Nano Banana 2.1（2026-10 GA、ID は実装時に要確認）。`aspect_ratio`（10 種＋3.1 Flash は 1:4 等）× `image_size`（`512`・`1K`・`2K`・`4K`）で寸法が決まる（例: 16:9 の 1K＝1376×768、2K＝2752×1536）。形式は png/jpeg のみ、透過なし、1 回 1 枚、SynthID 透かし入り。参照画像は最大 14 枚、マルチターン編集あり、マスクはプロンプトで指定。料金はトークン課金で 1 枚 $0.034（2.1 の 1K）〜$0.24（Pro の 4K）。出力トークン数は寸法ごとに固定の表がある。Thinking は無効にできない。

**B. Claude の画像トークン**（https://platform.claude.com/docs/en/build-with-claude/vision 、vision-coordinates）

- トークン = `ceil(w/28) × ceil(h/28)`。高解像度の段階（Claude 4.7 以降）は長辺 2,576 px・4,784 トークン、標準の段階は 1,568 px・1,568 トークンが上限で、超えるとアスペクト比を保って両方を満たす最大寸法へ縮小される。公式の参照実装（`resized_size()`、長辺の二分探索＋偶数丸め）をそのまま移植できる。
- 1 枚 8000×8000 px・10MB まで。1 リクエストに 20 枚を超える画像があると、各画像は 3,000 px 以内でないと拒否される。形式は JPEG・PNG・GIF・WebP（SVG 不可）。Token counting API で画像込みの数を検証できる。

**C. Claude Code の Read**（claude-code-guide の回答。数値は一部未確認）

- Read は大きな画像をモデルの上限に合わせて縮小・再圧縮してから送る。拒否は 128MB 超と decode できない画像（CMYK JPEG・アニメ WebP など）だけ。つまり元画像を読むと失敗せずに上限近いトークンを消費する。
- 会話内の画像は毎ターン再送されるので、20 枚超の 3,000 px 規則がセッション全体に効く。画像単位のトークンを見る公式手段は無い。
- 新規のサブエージェントの詳細は親に戻らない（要約だけ戻る）。**fork は親の履歴（画像を含む）を引き継ぐ**ので、確認の委任は新規のサブエージェントにする。

## 実行中に判明した変更

- 2026-11-24: プロバイダを OpenAI + Gemini に確定。OpenRouter と「近いサイズで作ってから合わせる」前提を Step2・3 に反映。Gemini は透過・WxH・`n`・マスクが無いので、それぞれ CLI 側で吸収またはエラーにする方針を Step2・4 に書いた。トークンの式を `w×h/750` から 28px パッチに改め Step3 の表の値を確定。

## 進め方

- **実行主体**: A・B はメインエージェントが `web-lookup` スキル（必要なら `claude-api` スキル）で調べる。C は `claude-code-guide` サブエージェントに質問として委任し、採否はメインが判断する。
- **TODO化**: (1) A の比較表を作りユーザーにプロバイダを確認、(2) B・C の値を確定、(3) Step2〜5 の本文へ反映、の 3 項目。
