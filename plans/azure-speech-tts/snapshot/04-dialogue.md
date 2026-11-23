---
type: Plan Step
status: planning-breakdown
---

# Step4: 対話台本から音声を作る `dialogue` サブコマンド

> [03-cli-core.md](03-cli-core.md) の続き。Step1 の調査結果（`<voice>` の数・音声の長さの上限、スタイル・HD 音声の対応）を前提にする。

## やること

- YAML の対話台本を読み、話者ごとに声を割り当てた SSML を作って、1 本の音声ファイルにする `azspeech dialogue <script.yaml>` を作る。
- 台本の形: `cast`（話者名 → 声・スタイル・速さ・高さ）、`defaults`（間合いなど）、`lines`（話者名・セリフ・任意で行ごとのスタイルや間合い）。
- 上限を超える台本は複数のリクエストに分けて合成し、つないで 1 ファイルにする。
- `--dry-run` で生成した SSML を出力し、合成せずに確認できるようにする。

## 読むべきファイル・実行推奨Grep

**Step3 の実装に乗せるため（優先度: 高）**

- 読む: `tools/azspeech/azspeech_core/ssml.py`・`client.py` — SSML の組み立てとエスケープ、合成の呼び出し
- 読む: Step1 の「調査結果」の上限とスタイルの節 — 分割の単位と、スタイルを付けられる声の条件

**台本の検証の書き方を揃えるため（優先度: 中）**

- Grep: `yaml.safe_load` in `tools/` — 既存ツールの YAML の読み込み方と検証エラーの出し方

## 触るファイル

### 新規

- `tools/azspeech/azspeech_core/script.py` — 台本の読み込みと検証（未定義の話者、空のセリフ、存在しないスタイルなど）
- `tools/azspeech/azspeech_core/dialogue.py` — 台本 → SSML（分割を含む）→ 合成 → 連結
- `tools/azspeech/examples/dialogue.example.yaml` — 2〜3 人の会話の見本
- `tools/azspeech/tests/test_script.py`・`test_dialogue.py` — 検証、SSML 生成、分割の境界、連結

### 変更

- `tools/azspeech/azspeech_cli.py` — `dialogue` サブコマンドの追加
- `tools/azspeech/pyproject.toml` — YAML の依存を追加
- `tools/azspeech/README.md` — 台本の形式と使い方

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| 分割と連結は例外ではなく通常の流れとして作る。分割は行の境界でだけ行い、1 行の途中では切らない | 1 行に `<voice>` が 1 つになるので、`<voice>` の数の上限によっては普通の長さの対話でも分割が要る。行の途中で切ると抑揚が不自然になる。1 行が単独で上限を超えたら、エラーにして分けるよう促す |
| 同じ話者が続く行は、スタイルなどの指定が同じなら 1 つの `<voice>` にまとめる（行の間は `<break>`） | `<voice>` の数を減らし、リクエスト数を抑える |
| 連結は ffmpeg を必須にしない。「mp3 をそのまま連結」か「`dialogue` は wav だけ」のどちらかを Step1 で確定する | 追加インストールなしで動かすため。wav から mp3 への変換は標準ライブラリではできない |
| 分割した各リクエストは Step3 のリトライ付きクライアントで順に送る | F0 のレート制限で 429 が返るため |
| 台本で指定したスタイルがその声で使えないときは、合成前にエラーにする（`voices` の一覧と照合） | Azure は未対応のスタイルを黙って無視することがあり、意図と違う音声になっても気づけない |
| 台本の `cast` で話者名と声を分ける | 同じ台本を声だけ差し替えて作り直せる。AI は話者名でセリフを書けばよい |

- セリフ中の `&`・`<` などは SSML のエスケープで扱う。台本には SSML を書かせない（細かい制御は `say --ssml` で行う）。
- 長い台本は合成の回数が増え、無料枠を早く使い切る。`--dry-run` の出力に合計文字数とリクエスト数を出す。

## ルール更新ポイント

- `tools/azspeech/README.md`（変更）: 台本の形式、分割の挙動、`--dry-run`、文字数と課金の関係

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: (1) 台本の読み込み・検証と SSML 生成（テスト込み）、(2) 分割・連結と `dialogue` サブコマンド、実機で見本の台本を合成して確認、の 2 項目。
