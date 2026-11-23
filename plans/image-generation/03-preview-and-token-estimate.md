---
type: Plan Step
status: implementing-done
---

# Step3: 縮小版・トークン推定・スライド向けの後処理

> [02-cli-core.md](02-cli-core.md) の続き。トークン計算の値は [01-research.md](01-research.md) の調査結果 B・C で確定済み（下の決定事項に反映）。

## やること

- `generate` のたびに目視用の縮小版を書き出し、元画像と縮小版それぞれについて、Claude が読んだときの推定トークン量を標準出力・サイドカーに足す。
- スライド向けの後処理（指定寸法へのリサイズ・トリミング・余白、形式変換と圧縮）を `generate` のオプションとして持たせる。
- 既存の画像ファイルにも同じことをする `inspect <file>...`（寸法・バイト数・推定トークン、`--preview` で縮小版も作る）を作る。

## 読むべきファイル・実行推奨Grep

**出力の形を揃えるため（優先度: 高）**

- 読む: `tools/llm/imagegen/imagegen_core/output.py`（Step2） — 標準出力の JSON とサイドカーの書き出し
- 読む: [01-research.md](01-research.md) の「調査結果」B・C — トークンの式、縮小の規則、Read の上限

**画像処理の書き方を確認するため（優先度: 中）**

- `web-lookup` の `ctx` で Pillow の `Image.thumbnail`・`ImageOps.fit`・`ImageOps.pad`・WebP / JPEG の保存オプションを確認する

## 触るファイル

### 新規

- `tools/llm/imagegen/imagegen_core/tokens.py` — 解像度の段階ごとの表（`high`: 長辺 2,576 px・4,784 トークン＝Claude 4.7 以降、`standard`: 1,568 px・1,568 トークン）、式 `ceil(w/28)×ceil(h/28)`、公式の参照実装 `resized_size()`（長辺の二分探索・偶数丸め）の移植
- `tools/llm/imagegen/imagegen_core/postprocess.py` — 縮小版の作成、`--fit` によるリサイズ・トリミング・余白、形式変換
- `tools/llm/imagegen/tests/test_tokens.py`・`test_postprocess.py`

### 変更

- `tools/llm/imagegen/imagegen_cli.py` — `generate` へのオプション追加と `inspect` サブコマンド
- `tools/llm/imagegen/imagegen_core/output.py` — 標準出力とサイドカーに縮小版のパスと推定トークンを足す
- `tools/llm/imagegen/README.md` — 縮小版・トークン推定・後処理の節

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                            | 理由                                                                                                                                                              |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 縮小版は `<name>.preview.jpg`（透過のある画像は `.webp`。どちらも RGB で保存し CMYK にしない）。既定の長辺は 768 px（`--preview-size` で変更）。16:9 なら 768×432＝448 トークン、512 px なら 209、1024 px なら 777 トークン                                                     | 構図・色・大きな破綻は 768 px で判断でき、元画像（16:9 の 2K なら上限の 4,784 前後）の 1/10 で済む。CMYK JPEG は Claude Code の Read が decode できないことがある |
| 推定トークンは「Claude 側で自動縮小された後の寸法」で計算し、`tokens_estimate`（元画像）と `preview_tokens_estimate`（縮小版）の両方を出す。基準の段階は既定 `high`、`--token-tier high                                                                                         | standard` と設定で変える                                                                                                                                          | Claude Code の Read も上限に合わせて縮小してから送る（閾値は未公開だが API と同じとみなす）。大きい画像は上限付近のトークン量になる |
| 規則の表には出典 URL と確認日をコメントで残し、値が変わったら表だけ直す                                                                                                                                                                                                         | 規則はモデル世代で変わる。README に更新方法を書く                                                                                                                 |
| `read_warnings` に該当する注意を並べる: 自動縮小される（上限のトークンを消費し、細部は縮小後の解像度でしか見えない）・長辺が 3,000 px を超える（会話内の画像が 20 枚を超えると API に拒否される）・CMYK やアニメーションで Read が失敗しうる・Claude が読めない形式（SVG など） | Claude Code の Read は 128MB 超と decode できない画像以外は拒否せず、黙ってトークンを消費する。読む前に分かるようにする                                           |
| テストの期待値は公式の表（1000×1000→1,296、1920×1080→高解像度 2,691／標準 1456×819・1,560、3840×2160→2576×1449・4,784、A4 1075×1520→標準で 924×1307）を使う。Token counting API での確認は任意（CLI からは呼ばない）                                                            | 式と縮小の規則は公式に参照実装があり決定的。生成のたびに API を呼ぶと遅く、キーも要る                                                                             |
| `--fit crop` は中央でトリミング、`--fit pad` は `--pad-color`（既定は透明か白）で余白、`--fit none` はモデルの出力のまま。主に Gemini（固定寸法）の出力を `--size` に合わせるのに使う                                                                                           | スライドの枠に合わせる典型的な 3 通り                                                                                                                             |
| HTML に載せるための圧縮（`--format webp --compression 80` など）は元画像に対して行う。縮小版は常に別ファイル                                                                                                                                                                    | 掲載用の画像と目視用の画像の役割を混ぜない                                                                                                                        |
| `inspect` は生成をしないのでキーも設定も要らないようにする                                                                                                                                                                                                                      | AI が手元のスクリーンショットや既存の画像を読む前の確認にも使える                                                                                                 |

## ルール更新ポイント

- `tools/llm/imagegen/README.md`（変更）: 縮小版とトークン推定の節（式・規則の表の出典・更新方法）、`--fit` と形式変換、`inspect`

## 進め方

- **実行主体**: メインエージェント。`tokens.py` と `postprocess.py` は API を使わないので、手元の見本画像でテストを書く。
- **TODO化**: (1) `tokens.py` とテスト、(2) `postprocess.py` と `generate` への組み込み、(3) `inspect` と README、の 3 項目。それぞれ `tools/` でコミットする。

## 実行中に判明した変更

- 2026-11-24（Step1 完了時）: トークンの式を 28px パッチと 2 段階の上限に確定、縮小版の既定を長辺 768 px に決定、`read_warning` を Claude Code の実際の挙動（拒否ではなく縮小）に合わせて `read_warnings` に変更、テストの期待値を公式の表に決定。`--token-model` を `--token-tier` に改名。
- 2026-11-24（Step3 完了）:
  - 設定に `preview_size`（`IMAGEGEN_PREVIEW_SIZE`）と `token_tier`（`IMAGEGEN_TOKEN_TIER`）を足した。`inspect` は設定を読まず、既定値（768・`high`）を使う。
  - 縮小版も上書き検査の対象にした（`--force` が無ければ止める）。`--force` のときは、もう一方の種類の古い縮小版（`.jpg`／`.webp`）を消す。既定の出力先の名前の衝突回避も縮小版を見る。
  - `--dry-run` の行にも、仕上がりの寸法（`--fit` 後）での `tokens_estimate`・`read_size`・`read_warnings`・`preview_tokens_estimate` を足した（Step4 の `batch --dry-run` で使える）。
  - `read_warnings` に 8,000 px 超・10MB 超・128MB 超も足した。SVG は `inspect` で寸法なしの行と警告を出す。読めないファイルは `error` の行を出して続け、終了コード 1。
  - `--pad-color` は `--fit pad` のときだけ、`--fit crop|pad` は `--size` が必須（どちらも呼ぶ前に終了コード 2）。Gemini で寸法が違うときは `--fit` の付け方を標準エラーで案内する。
  - Token counting API での推定値の確認は行っていない（任意）。期待値は公式の表の値で、すべて一致した。Claude Code の Read の縮小の閾値は未確認のまま（API と同じとみなす）。
