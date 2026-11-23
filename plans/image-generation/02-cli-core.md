---
type: Plan Step
status: implementing-done
---

# Step2: `imagegen` CLI の土台（設定・プロバイダ層・`generate`・出力）

> [01-research.md](01-research.md) の調査結果を前提にする。採用プロバイダは OpenAI（Image API）と Gemini（Interactions API）の 2 つ。

## やること

- `tools/llm/imagegen/` に Python（uv）の CLI パッケージを作る。
- 設定（キー・既定のプロバイダとモデル・出力先）の読み込み、プロバイダの差を吸収する層、エラーとリトライの扱いを `imagegen_core/` に置く。
- サブコマンド `generate`（プロンプト → 画像ファイル）と `models`（使えるモデルと、モデルごとに指定できる値の一覧）を作る。
- 書き出した画像ごとにサイドカー JSON を書き、標準出力には 1 行の JSON を出す。
- `--version`・`--ai-help`・`config`（読み込んだ設定と各値の出どころ。キーは有無だけ）を持たせる。

## 読むべきファイル・実行推奨Grep

**レイヤー設定と CLI の形を揃えるため（優先度: 高）**

- 読む: `maintenance/docs/tool-conventions.md` — 版数の SSOT、`--version`、レイヤー設定の解決順、必須キーが無いときのエラー文
- 読む: `tools/azspeech/azspeech_core/config.py`・`azspeech_cli.py` — 直近に作ったレイヤー設定・`config` サブコマンド・終了コードの実装
- 読む: `tools/azspeech/pyproject.toml` — パッケージ構成とエントリポイント
- 読む: `maintenance/docs/tools-directory-layout.md` — README / AGENTS.md / CLAUDE.md のチェーン

**プロバイダ呼び出しと出力先を確認するため（優先度: 中）**

- 読む: `tools/azspeech/azspeech_core/client.py` — 429・5xx のリトライ、エラー本文の出し方
- 読む: `tools/azspeech/azspeech_core/output.py` — git ルート基準の `temp/` への出力先の決め方
- 読む: `maintenance/docs/uv-workspace.md` — ルート `pyproject.toml` の workspace メンバーへの追加手順
- Grep: `OPENAI_API_KEY` in `tools/llm/aim/` — 既存ツールでの OpenAI キーの読み方を揃える
- `web-lookup` の `tav extract` で OpenAI の Image API リファレンス（`/v1/images/generations` の全パラメーターと `usage` の形）と Gemini の Interactions API（`response_format`・応答の画像部分・`usageMetadata` の形）、Gemini の現行モデル ID（Nano Banana 2.1 の ID）を実装直前に確認する

## 触るファイル

### 新規

- `tools/llm/imagegen/pyproject.toml` — パッケージ定義（依存は `httpx`・`Pillow`。両プロバイダとも SDK は使わず REST を `httpx` で呼ぶ）、`[project.scripts] imagegen = ...`
- `tools/llm/imagegen/imagegen_cli.py` — 引数解析とサブコマンドの振り分け
- `tools/llm/imagegen/imagegen_core/config.py` — レイヤー設定（環境変数 → プロジェクト設定 `.imagegen.toml` → グローバル設定 → 既定値）
- `tools/llm/imagegen/imagegen_core/providers/` — 共通のリクエスト型（プロンプト・寸法・品質・形式・背景・枚数）と、`openai.py`・`gemini.py` のアダプター。共通のオプションをプロバイダの値に変換し、対応していない指定は呼ぶ前にエラーにする
- `tools/llm/imagegen/imagegen_core/models.py` — モデルごとの対応値（寸法の決め方・品質・形式・透過・`n` の可否）と単価の表。Gemini はアスペクト比 × `image_size` ごとの寸法と出力トークン数の表も持つ（出典 URL と確認日をコメントに残す）
- `tools/llm/imagegen/imagegen_core/output.py` — 出力先の決定、画像の書き出し、サイドカー JSON
- `tools/llm/imagegen/tests/` — 設定の解決、オプションの検証と変換、HTTP をモックしたアダプターのテスト
- `tools/llm/imagegen/config.example.toml` — グローバル設定の見本（キーは空）
- `tools/llm/imagegen/README.md` / `AGENTS.md` / `CLAUDE.md`

### 変更

- `pyproject.toml` / `uv.lock` — workspace メンバーに `tools/llm/imagegen` を追加

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                | 理由                                                                                                        |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 出力先は `-o/--out <path>` で指定する。省略時は git ルート基準の `temp/imagegen/` に、プロンプトから作った名前で書く。親ディレクトリは作る。既存ファイルは `--force` が無ければ上書きしない                                                                                         | スライドの HTML から相対パスで参照する場所に直接書けるようにする。AI が誤って既存の画像を消さないようにする |
| 拡張子と `--format` が食い違ったらエラーにする。`--format` 省略時は拡張子から決める                                                                                                                                                                                                 | 中身と拡張子が違うファイルを作らない                                                                        |
| 共通オプションは `--provider`・`--model`・寸法（`--size WxH`、または `--aspect 16:9` と `--resolution 1K                                                                                                                                                                            | 2K                                                                                                          | 4K`）・`--quality`・`--format`・`--compression`・`--background transparent`・`-n`。プロバイダ固有の値（OpenAI の `complexity`・`moderation`、Gemini の `thinking_level`など）は`--param key=value` で素通しする | よく使う指定はプロバイダをまたいで同じ名前で書ける。細かい指定も CLI を直さずに渡せる。シードはどちらの API にも無いので持たない |
| 寸法の変換: OpenAI は `--aspect`＋`--resolution` から 16 の倍数の `WxH` を計算して渡す（制約外ならエラー）。Gemini は `--size WxH` を最も近いアスペクト比と `image_size` に変換して生成し、Step3 の後処理（`--fit crop                                                              | pad                                                                                                         | none`）で指定寸法に合わせる。黙って変えず、標準エラーに何をしたかを出す                                                                                                                                         | OpenAI は寸法を自由に指定でき、Gemini はアスペクト比 × 段階の固定寸法しか作れない                                                |
| Gemini で対応しない指定の扱い: `--background transparent` はエラー（透過が要るなら OpenAI を使うよう案内）。`--quality` は `auto` 以外ならエラー。`--format webp` は PNG で受けて Pillow で変換し、その旨を出す。`-n` は 1 枚ずつ並列に呼ぶ                                         | 黙って無視すると、AI が指定どおりの画像ができたと誤解する                                                   |
| 既定のプロバイダは `openai`、既定のモデルは OpenAI の Flare 系（`gpt-image-2.6-flare` か `2.5-flare`。実装時に Organization Verification の要否とあわせて確認）、既定の品質は `medium`                                                                                              | 透過・`WxH`・圧縮率まで細かく指定できるのは OpenAI。Flare は速い                                            |
| `-n` が 2 以上のときは `name-1.png`・`name-2.png` のように連番にする                                                                                                                                                                                                                | 1 つの `--out` で複数枚を受けられる                                                                         |
| 標準出力は画像ごとに 1 行の JSON（`path`・`width`・`height`・`bytes`・`model`・`cost_usd`。Step3 で縮小版とトークン推定を足す）。人向けの表示は `--human`                                                                                                                           | AI が後続処理でパスや寸法を拾いやすい。画像を読まずに結果を判断できる                                       |
| サイドカー `<name>.json` には、標準出力の内容に加えて、プロンプト・全パラメーター・プロバイダが返した修正後のプロンプト（あれば）・生成日時を書く。`--no-sidecar` で止められる                                                                                                      | 同じ条件で作り直す、少し変えて作り直す、が画像を読まずにできる                                              |
| 費用は応答の使用量から計算する（OpenAI は `usage` の出力・入力トークン × 単価、Gemini は使用量の画像出力トークン × モデルの単価。無ければ寸法ごとの表から）。呼ぶ前の見込みは、OpenAI は品質 × 寸法の概算表、Gemini は寸法ごとのトークン表から出し、`--max-cost` を超えるなら止める | 高画質・複数枚で費用がかさむのを防ぐ。OpenAI は品質で出力トークンが大きく変わる（1024² で約 $0.006〜$0.21） |
| 429・5xx は数回リトライする。タイムアウトは既定 180 秒（`--timeout` で変更）                                                                                                                                                                                                        | OpenAI は複雑なプロンプトで最大 2 分かかる。Gemini も Thinking が無効にできない                             |
| キーは `OPENAI_API_KEY`・`GEMINI_API_KEY`（とグローバル設定の対応するキー）。使うプロバイダのキーだけを必須にする                                                                                                                                                                   | 片方のキーしか持たない人でも使える                                                                          |
| キーはグローバル設定と環境変数からだけ読み、プロジェクト設定にキーがあればエラーで止める                                                                                                                                                                                            | `tool-conventions.md` の規約。リポジトリにキーが入る経路を作らない                                          |

- `config.example.toml` はグローバル設定の見本でリポジトリ内に実体を置かないので、`registry/local-configs.yaml` には載せない（`azspeech` と同じ扱い）。
- 終了コードは 0 成功・1 設定/API/ファイルのエラー・2 引数の誤り（`azspeech` に揃える）。

## ルール更新ポイント

- `tools/llm/imagegen/README.md`（新規）: セットアップ（キー）、`generate`・`models`・`config` の使い方、出力ファイルとサイドカーの形式、設定の解決順、費用の注意

## 進め方

- **実行主体**: メインエージェント。テストは HTTP をモックして書き、実際の生成はユーザーの確認後に、各プロバイダの低画質・1K で 1 回ずつだけ確認する。
- **TODO化**: (1) パッケージの骨格と設定・テスト、(2) プロバイダ層と `models`、(3) `generate`・サイドカー・README、の 3 項目。それぞれ `tools/` でコミットする。

## 実行中に判明した変更

- 2026-11-24（Step1 完了時）: プロバイダを OpenAI + Gemini に確定し、寸法の変換・Gemini で対応しない指定の扱い・既定値・費用の計算・タイムアウト・キーを決定事項に反映。`--seed` を削除（どちらの API にも無い）。SDK は使わない。
- 2026-11-24（実装時）:
  - Nano Banana 2.1 のモデル ID は `gemini-nano-banana-2.1`（料金ページ）。Gemini の既定モデルにした。
  - Interactions API の `response_format`（image）の `mime_type` は OpenAPI 上 `image/jpeg` だけ。png / webp は `mime_type` を付けずに受け、Pillow で変換する。応答の画像は `steps[].type == "model_output"` の `content[].type == "image"`（`data` は base64）。使用量は `usage.output_tokens_by_modality`（`modality: "image"`）。
  - OpenAI の既定モデルは `gpt-image-2.5-flare` にした。2.6 系は low / medium の出力トークンが 2.5 の 3〜4 倍（1024² medium で 439 → 1449 tok）で、既定の medium では 2.5 が約 1/3 の費用。品質ごとのトークン数の表は `models.py`。
  - OpenAI の `--aspect`/`--resolution` は総画素数（1K ≈ 1024²、2K ≈ 2048²、4K = 8,294,400）から 16 の倍数に切り下げて `WxH` を決める（16:9 1K → 1360x768）。
  - `--fit`（Gemini の指定寸法への合わせ込み）は Step3 の担当のまま。Step2 では生成寸法と `requested_size` を出し、標準エラーで知らせるだけ。
  - タイムアウトは課金済みの可能性があるので再試行しない（接続エラーと 429・5xx だけ再試行）。
  - `--dry-run` を前倒しで `generate` に入れた（キー不要で出力先と見込み費用を出す）。
  - `gemini-3.1-flash-lite-image` は料金を確認できず、モデル表に入れていない。
  - 実機確認（2026-11-24）: OpenAI `gpt-image-2.5-flare` low 1024² は出力 196 tok・$0.006（表どおり）。Gemini `gemini-nano-banana-2.1` 16:9 1K は 1376x768・画像 1120 tok・$0.0336 で、PNG を頼んでも JPEG が返り変換した。Gemini は別に思考 703 tok などを出力しており、単価が未確認のため `cost_usd` に含めていない（README に明記）。Step3 以降で単価が分かれば足す。
