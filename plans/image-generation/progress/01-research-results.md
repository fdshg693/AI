# Step1 調査結果（詳細ログ）

調査日: 2026-11-24。要約と後続ステップへの反映は [01-research.md](../01-research.md) の「調査結果」とStep2〜5の本文が正本。ここは根拠の記録。

## A. プロバイダの比較

### 比較表

| 観点           | OpenAI（Image API）                                                                                                                                                                                                                    | Google Gemini（Nano Banana）                                                                                                                                                                                                                                                                  | OpenRouter（Image API）                                                                        |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 現行モデル     | `gpt-image-2.5-sunburst`／`-flare`、`gpt-image-2.6-sunburst`／`-flare`（Sunburst＝精密な編集、Flare＝速い日常の生成）。`gpt-image-2` も現役。`gpt-image-1` は 2026-10-23 に停止、1.5・1 Mini は 2026-12-01 に停止予定                  | `gemini-3.1-flash-image`（Nano Banana 2、既定の推奨）、`gemini-3.1-flash-lite-image`（2 Lite）、`gemini-3-pro-image`（Pro）、Nano Banana 2.1（2026-10 GA、Flash 系の後継。ID は公式ページの抜粋で確認できず）。`gemini-2.5-flash-image` は 2026-10-02 に退役。Imagen は Gemini API で停止済み | OpenAI・Gemini・Seedream などを同じ形で呼ぶ                                                    |
| エンドポイント | `POST /v1/images/generations`・`/v1/images/edits`（応答は base64）。Responses API の画像生成ツールもある                                                                                                                               | `POST /v1beta/interactions`（`response_format` に `type: "image"`・`mime_type`・`aspect_ratio`・`image_size`）。ヘッダー `x-goog-api-key`                                                                                                                                                     | 専用 Image API。`/api/v1/images/models` でモデルと `supported_parameters` を取れる             |
| サイズ         | `size` に `WxH` を自由指定。両辺 16 の倍数、長辺 ≤ 3840、比 1:3〜3:1、総画素 655,360〜8,294,400。2560×1440 超は experimental。推奨は 1024×1024・1536×1024・1024×1536。`auto` あり                                                      | `aspect_ratio`（1:1・2:3・3:2・3:4・4:3・4:5・5:4・9:16・16:9・21:9、3.1 Flash は 1:4・4:1・1:8・8:1 も）× `image_size`（`512`（3.1 Flash のみ）・`1K`・`2K`・`4K`。大文字の K 必須）。16:9 は 1K で 1376×768、2K で 2752×1536                                                                | `resolution`（512〜4K）・`aspect_ratio`・`size`（tier か WxH）。プロバイダの対応値に丸められる |
| 品質           | `quality`: `low`・`medium`・`high`・`xhigh`・`max`・`auto`（2.5／2.6。`gpt-image-2` は high まで）。2.6 は別に `complexity`（low／medium／high、既定 high、追加料金なし）                                                              | 品質の段階は無い。3.1 Flash／Lite は `thinking_level`（`minimal` 既定・`high`）                                                                                                                                                                                                               | `quality`（auto／low／medium／high。無いプロバイダは無視）                                     |
| 形式           | `png`（既定）・`jpeg`・`webp`（`output_compression` 0〜100）。2.6 は `svg`（generations のみ・n=1）・`gif`（`frame_count`・`frame_duration_ms`）                                                                                       | `mime_type`: `image/png`・`image/jpeg`                                                                                                                                                                                                                                                        | `png`・`jpeg`・`webp`・`svg`・`gif`（モデル次第）                                              |
| 透過背景       | `background: "transparent"`（png／webp）。`gpt-image-2` は当初非対応→ 2026-08-21 に対応                                                                                                                                                | なし（公式ページに記載なし）                                                                                                                                                                                                                                                                  | `background`（モデル次第）                                                                     |
| 枚数           | `n`（SVG は 1）                                                                                                                                                                                                                        | 1 回 1 枚（中間画像を最大 2 枚作るが最終は 1 枚）                                                                                                                                                                                                                                             | `n`                                                                                            |
| 編集・参照     | `/v1/images/edits` に参照画像（複数）・マスク（アルファ付き、元画像と同形式・同サイズ、50MB 未満）。2.5／2.6 はマークアップでの部分編集                                                                                                | 参照画像を最大 14 枚（3.1 Flash は物体 10 枚まで等、モデルで内訳が違う）。マルチターン編集（`previous_interaction_id`）。マスクは「意味でのマスク」（プロンプト）                                                                                                                             | `supported_parameters` 次第                                                                    |
| 料金           | 2.5／2.6: 画像出力 $30/1M トークン、画像入力 $8/1M、テキスト入力 $5/1M。1024² の目安 low ≈ $0.006・medium ≈ $0.053・high ≈ $0.211（`gpt-image-2` の表。2.5／2.6 も同程度のレンジ）。品質とサイズで出力トークンが変わる。応答に `usage` | 2.1: 出力 $30/1M、1K=1120 tok（$0.0336）・2K=1680（$0.0504）・4K=3780（$0.113）。3.1 Flash: $60/1M、0.5K $0.045・1K $0.067・2K $0.101・4K $0.151。Pro: $120/1M、1K〜2K $0.134・4K $0.24。Batch は半額                                                                                         | 応答に `usage.cost`（USD）                                                                     |
| 速度           | 複雑なプロンプトで最大 2 分。`gpt-image-2` の 4K high は 2 分近い                                                                                                                                                                      | Thinking が既定で有効（無効化不可）                                                                                                                                                                                                                                                           | 例: gpt-image-2 16:9 high で 94 秒                                                             |
| その他         | API Organization Verification が要る場合がある。`moderation`: `auto`／`low`。`partial_images` のストリーミング（1 枚あたり +100 出力トークン）                                                                                         | 生成画像すべてに SynthID 透かし。Google 検索グラウンディング                                                                                                                                                                                                                                  | キーは `aim2` と共通                                                                           |
| キー           | `OPENAI_API_KEY`（`aim` で既に保有）                                                                                                                                                                                                   | `GEMINI_API_KEY`（新規）                                                                                                                                                                                                                                                                      | `OPENROUTER_API_KEY`（`aim2` で既に保有）                                                      |

### 文字の描画・一貫性

- OpenAI 公式の Limitations: 文字の配置と鮮明さ、繰り返し登場するキャラクター・ブランド要素の一貫性、レイアウトに敏感な構図に弱さが残る。
- Gemini は「正確な文字描画」と参照画像による一貫性（キャラクター 360 度など）を前面に出している。
- いずれも「画像内に文字を描かせず HTML で書く」方針（00-overview の決定）を変える理由にはならない。

### 採否

ユーザーの選択: **OpenAI 直 + Gemini 直**（2026-11-24、AskUserQuestion）。OpenRouter は採用しない。

### 参照 URL

- OpenAI: https://platform.openai.com/docs/guides/image-generation （Customize Image Output・Cost and latency・Earlier GPT Image models・Limitations）
- Gemini: https://ai.google.dev/gemini-api/docs/image-generation （Aspect ratios and image size の表・Thinking・14 reference images・SynthID）、https://ai.google.dev/gemini-api/docs/pricing
- OpenRouter: https://openrouter.ai/docs/guides/overview/multimodal/image-generation
- 第三者の価格比較（裏取り用）: costgoat.com/pricing/openai-images、movcl.com の比較表（Nano Banana 2.1 のトークン数が公式の生成ガイドでは 4K=2520、料金ページでは 3780 と食い違う指摘あり。料金ページの値を採用）

## B. Claude が画像を読むときのトークン

出典: https://platform.claude.com/docs/en/build-with-claude/vision 、https://platform.claude.com/docs/en/build-with-claude/vision-coordinates

- トークン = `ceil(w/28) × ceil(h/28)`（28×28 パッチ＝1 視覚トークン）。旧来の `w×h/750` ではない。
- 解像度の段階:

  | 段階            | モデル                                                                                                                    | 長辺の上限 | 視覚トークンの上限 |
  | --------------- | ------------------------------------------------------------------------------------------------------------------------- | ---------- | ------------------ |
  | High-resolution | Claude 4.7 以降（Opus 4.7/4.8/5/5.5、Sonnet 5/5.5、Fable、Haiku 5.5 も含むかは表の記載が「Claude 4.7 and later models」） | 2,576 px   | 4,784              |
  | Standard        | それ以外（Haiku 4.5、Sonnet 4.6、Opus 4.6 以前）                                                                          | 1,568 px   | 1,568              |

- 縮小の規則: アスペクト比を保ったまま、(1) `ceil(w/28)*28` と `ceil(h/28)*28` が長辺上限以下、(2) トークンが上限以下、の両方を満たす最大の寸法へ。長辺で二分探索し、短辺は `round()`（偶数丸め）。公式の Python 参照実装 `resized_size()` をそのまま移植できる。縮小後に右下を 28 の倍数まで余白で埋める（トークン計算は縮小後の寸法で）。
- 目安（公式表）: 1000×1000 → 1,296 tok、1920×1080 → 高解像度 2,691 tok／標準 1456×819・1,560 tok、3840×2160 → 高解像度 2576×1449・4,784 tok。
- 上限: 1 枚 8000×8000 px、1 枚 10MB（base64、API）・5MB（Bedrock）。1 リクエスト 600 枚（200k コンテキストのモデルは 100）。**1 リクエストに 20 枚を超える画像があると、各画像に厳しい寸法上限がかかる（3,000 px 以下なら全プラットフォームで安全）**。リクエスト全体 128MB。
- 形式: JPEG・PNG・GIF（先頭フレームのみ）・WebP。SVG は非対応。
- `transformations`／`"oversized_image": "error"` で縮小せずエラーにもできる（CLI では使わない）。
- Token counting API（`messages.count_tokens`）で画像付きのトークン数を数えられる（推定値の検証用。CLI からは呼ばない）。
- 縮小版の既定寸法の検討: 長辺 512 の 16:9（512×288）は `19×11=209` tok、長辺 768（768×432）は `28×16=448` tok、長辺 1024（1024×576）は `37×21=777` tok。構図と色の確認なら 512〜768 で十分。

## C. Claude Code の Read と画像

claude-code-guide サブエージェントの回答（2026-11-24）。数値の裏付けが Claude Code のドキュメントに無いものは「未確認」。

- Read は大きな画像を「モデルの画像サイズ上限に合わせて縮小・再圧縮してから送る」（https://code.claude.com/docs/en/tools-reference.md#read-tool-behavior ）。閾値・目標寸法は**未確認**。API の規則（B）と同じとみなして推定するのが妥当。
  - つまり大きな元画像を Read しても失敗はせず、上限付近（高解像度の段階で最大 4,784 tok）を消費するだけ。「うっかり読むとトークンを浪費する」が実害の中心。
- Read が拒否するのは 128MB 超の画像ファイルだけ（https://code.claude.com/docs/en/errors.md#file-is-too-large-to-read-as-an-image ）。CMYK JPEG・アニメ WebP は decode できずに拒否される場合がある（"Unable to resize image"）。
- 形式: PNG・JPEG・GIF・WebP が明記。SVG・BMP・TIFF は**未確認**（SVG はテキストとして読まれる可能性）。→ 縮小版は JPEG／WebP（RGB）で作る。
- 枚数: Claude Code 独自の上限は**未確認**。API の規則（20 枚超で各画像 3,000 px 以内）は、会話内の画像が毎ターン再送されるので効いてくる。超過時は "Request too large"・"unprocessable" で古い画像を除いて再送する挙動がある。→ 縮小版は長辺 3,000 px を大きく下回る値にし、1 セッションで読む枚数を抑える方針をスキルに書く。
- サブエージェント: 新しいコンテキストで起動し、詳細はサブエージェント側に残って要約だけが戻る（https://code.claude.com/docs/en/sub-agents.md#what-loads-at-startup ）。画像に限った記述は無く**未確認**だが原則から妥当。**fork は親の履歴（親の画像も）を引き継ぐ**ので、品質確認の委任は fork ではなく新規のサブエージェントにする。報告の形式と長さは依頼文で指定する。
- トークンの確認: `/context`（カテゴリ別）、`/usage`。画像単位の内訳を出す公式手段は無い（OpenTelemetry も Read の画像は `tool.output` に記録しない）。→ CLI の推定値がほぼ唯一の目安になる。
- 補足: MCP の画像結果は縮小・圧縮した複製が会話に入る（今回は CLI なので対象外）。
