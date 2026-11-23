---
type: Plan Step
status: planning-research
---

# Step4: スタイルを揃えた複数枚の生成（`batch`）と、参照画像による編集

> [03-preview-and-token-estimate.md](03-preview-and-token-estimate.md) の続き。編集は [01-research.md](01-research.md) で採用した OpenAI・Gemini のどちらも参照画像に対応しているので作る（マスクは OpenAI だけ）。

## やること

- YAML の仕様（共通のスタイル指示・既定のパラメーター・画像ごとのプロンプトと出力パス）から複数枚を生成する `batch <spec.yaml>` を作る。`--dry-run` で、API を呼ばずに枚数・概算費用・推定トークンの合計を出す。
- 参照画像を渡す `generate --ref <image>...`（複数可）と、OpenAI だけが対応するマスク `--mask <png>` を作る。OpenAI は `/v1/images/edits`、Gemini は Interactions API の入力に画像を足す形で送る。
- 見本の仕様 `examples/batch.example.yaml` を置く。

## 読むべきファイル・実行推奨Grep

**台本形式の前例を確認するため（優先度: 高）**

- 読む: `tools/azspeech/examples/dialogue.example.yaml`・`tools/azspeech/azspeech_core/` の台本の検証部分 — YAML の検証とエラー文の出し方、`--dry-run` の出し方
- 読む: `tools/llm/imagegen/imagegen_core/providers/`（Step2） — 共通リクエスト型に参照画像を足す場所

**並列実行を確認するため（優先度: 中）**

- Grep: `--parallel` in `tools/llm/aim/` — 並列呼び出しの前例と上限の決め方

## 触るファイル

### 新規

- `tools/llm/imagegen/imagegen_core/batch.py` — 仕様の読み込みと検証、共通スタイルとの結合、並列実行
- `tools/llm/imagegen/examples/batch.example.yaml` — スライド 1 デッキ分（表紙・章扉・図解の挿絵など）の見本
- `tools/llm/imagegen/tests/test_batch.py`

### 変更

- `tools/llm/imagegen/imagegen_cli.py` — `batch` と `generate --ref`・`--mask`
- `tools/llm/imagegen/imagegen_core/providers/` — 参照画像・マスクの受け渡し
- `tools/llm/imagegen/README.md` — 仕様の形式、`batch`・`--ref`・`--mask` の使い方

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| 仕様は `style`（全画像の先頭に付ける共通指示）・`defaults`（サイズ・品質など）・`images`（`id`・`prompt`・`out`・個別の上書き）。`out` は仕様ファイルからの相対パス | スライドの画像の画風を揃えるには、共通の指示を毎回同じ文で付けるのが確実。HTML と同じフォルダに仕様を置けば相対パスがそのまま使える |
| 既に `out` があり、サイドカーのプロンプトとパラメーターが同じ画像は作り直さない。`--force` か `--only <id>` で作り直す | 1 枚だけ直したいときに全部を作り直して費用をかけない |
| 並列数は既定で小さく（2〜4）し、`--concurrency` で変える | 画像 API のレート制限は厳しめ |
| 全体の結果は画像ごとの JSON 行に加えて、最後に合計（枚数・費用・推定トークン）の 1 行を出す | AI が 1 デッキ分の費用と、縮小版を全部読んだときのトークン量を一目で把握できる |
| `--max-cost` は仕様全体の合計に対して効かせ、`--dry-run` の見積もりで超えるなら呼ばない | 枚数が多いと費用の見落としが起きやすい |
| 参照画像の枚数と大きさはプロバイダごとに検査する（Gemini は最大 14 枚でモデルごとに内訳が違う、OpenAI のマスクは元画像と同じ形式・同じ寸法・アルファ付き・50MB 未満）。大きすぎる画像は上限に合わせて縮小してから送り、何をしたかを標準エラーに出す | API の入力上限で失敗するのを避ける |
| `--mask` を Gemini に指定したらエラーにし、プロンプトで場所を指定するよう案内する | Gemini はマスク画像を受けず、意味での指定（「左の人物だけ消して」）で編集する |
| 参照画像は入力トークンとして課金される（OpenAI は画像入力 $8/1M・常に高忠実度、Gemini は入力単価）。`--dry-run` と `--max-cost` の見込みに足す | 参照画像を何枚も付けると入力側の費用が無視できない |
| `batch` の画風の揃え方は「共通の `style` 文」に加えて、1 枚目（または指定した画像）を後続の `--ref` に渡す `style_ref` を仕様に持たせる | 両プロバイダとも参照画像で一貫性を上げられる。Gemini はキャラクター・物体の一貫性を参照画像で保つ設計 |

## ルール更新ポイント

- `tools/llm/imagegen/README.md`（変更）: `batch` の仕様の形式と再生成の規則、`edit` の使い方と入力の上限

## 進め方

- **実行主体**: メインエージェント。実機確認はユーザーの確認後に、見本の仕様を低画質で 1 回だけ流す。
- **TODO化**: (1) `batch`・見本・テスト、(2) `--ref`・`--mask` と README、の 2 項目。それぞれ `tools/` でコミットする。

## 実行中に判明した変更

- 2026-11-24（Step1 完了時）: 編集を削らず作ることに確定（両プロバイダが参照画像に対応）。`edit` サブコマンドではなく `generate --ref`／`--mask` にし、マスクは OpenAI のみ、参照画像の上限・入力費用・`style_ref` を決定事項に追加。Gemini の Batch API（半額）は対象外。
