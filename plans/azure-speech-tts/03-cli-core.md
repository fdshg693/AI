---
type: Plan Step
status: implementing-done
---

# Step3: `azspeech` CLI の土台（設定・REST クライアント・`voices`・`say`）

> [01-research-azure-speech.md](01-research-azure-speech.md) の調査結果（REST の仕様・出力形式・上限）を前提にする。

## 実行中に判明した変更

- Step1 の結果で、エンドポイント・ヘッダー・出力形式名・リトライ方針・HD 音声の制約・声の一覧をキャッシュしない判断を決定事項に書き足した。
- 実装（2026-11-23）: TODO(1)〜(3) を完了（テスト 43 件・ruff 通過）。プランからの差分は次のとおり。
  - 声の一覧の絞り込みと表示を `azspeech_core/voices.py` に分けた（Step4 で声の存在確認・`WordsPerMinute` の取得に使う）
  - `azspeech config`（読み込んだ設定ファイルと各値の出どころ。キーは有無だけ）を足した（`tool-conventions.md` の「検証と可視化」）。設定値の環境変数は `AZURE_SPEECH_KEY`・`AZURE_SPEECH_REGION`・`AZURE_SPEECH_ENDPOINT`・`AZSPEECH_OUTPUT_DIR`、グローバル設定の差し替えは `AZSPEECH_CONFIG_HOME`
  - `say --print-ssml`（API を呼ばずに SSML と課金文字数の概算を出す。設定も不要）を足した
  - `say` の既定の声は `ja-JP-NanamiNeural`。10 分超えの警告は、まず言語ごとの既定の速さ（ja 300 字/分）で概算し、7 分を超えたときだけ声の一覧を 1 回取って `WordsPerMinute` で計算し直す（短い文で毎回一覧を呼ばないため）。`--rate` の倍率も反映する。HD 音声は一覧に `WordsPerMinute` が無い
  - `--rate`・`--pitch`・`--style` の形式と `--style-degree`（0.01〜2、`--style` 必須）も合成前に検査する（Azure が黙って無視するため）
  - 終了コードは 0 成功・1 設定/API/ファイルのエラー・2 引数の誤り
- 実機（2026-11-23）: `voices --locale ja-JP`（10 声）、`say` の mp3・wav・`--style cheerful`・HD 音声の合成を確認した。Azure の mp3 は `MPEG ADTS, layer III, 96 kbps, 24 kHz, mono` で、ID3・Xing ヘッダーが無く先頭から MPEG フレーム（Step4 の mp3 連結に有利）。存在しない声は HTTP 400 で応答本文が空だったので、400 のヒントに `azspeech voices` での確認を書いた

## やること

- `tools/azspeech/` に Python（uv）の CLI パッケージを作る。
- 設定（キー・リージョン・出力先）の読み込み、REST クライアント、エラーの扱いを `azspeech_core/` に置く。
- サブコマンド `voices`（ロケール・性別・スタイルの有無で絞り込んだ声の一覧）と `say`（1 話者のテキスト、または SSML ファイルを音声ファイルに変換）を作る。
- `--version` と `--ai-help` を持たせる。

## 読むべきファイル・実行推奨Grep

**レイヤー設定と CLI の形を揃えるため（優先度: 高）**

- 読む: `maintenance/docs/tool-conventions.md` — 版数の SSOT、`--version`、レイヤー設定の解決順、必須キーが無いときのエラー文
- 読む: `tools/web-research/tav-cli/tav_core/environment.py` — レイヤー設定の参照実装
- 読む: `tools/web-research/tav-cli/pyproject.toml`・`tav_cli.py` — パッケージ構成（`py-modules` とパッケージの併用）とエントリポイント
- 読む: `maintenance/docs/tools-directory-layout.md` — README / AGENTS.md / CLAUDE.md のチェーン

**ワークスペースと検査を確認するため（優先度: 中）**

- 読む: `maintenance/docs/uv-workspace.md` — ルート `pyproject.toml` の workspace メンバーへの追加手順
- Grep: `--ai-help` in `tools/` — 既存 CLI の AI 向けヘルプの出し方
- Grep: `temp/` in `tools/web-research/tav-cli/tav_core/` — git ルート基準の出力先の決め方

## 触るファイル

### 新規

- `tools/azspeech/pyproject.toml` — パッケージ定義（依存は `httpx` と TOML 読み込み程度）、`[project.scripts] azspeech = ...`
- `tools/azspeech/azspeech_cli.py` — 引数解析とサブコマンドの振り分け
- `tools/azspeech/azspeech_core/config.py` — レイヤー設定（環境変数 → プロジェクト設定 `.azspeech.toml` → グローバル設定 → 既定値）。値は `key`・`region`（必須）と、STT 用に任意の `endpoint`（`https://{name}.cognitiveservices.azure.com`）
- `tools/azspeech/azspeech_core/client.py` — TTS の合成と声の一覧の REST 呼び出し、エラーの変換
- `tools/azspeech/azspeech_core/ssml.py` — テキストを SSML に包む処理とエスケープ（Step4 でも使う）
- `tools/azspeech/azspeech_core/output.py` — 出力先の決定と書き出し
- `tools/azspeech/tests/` — 設定の解決、SSML 生成、HTTP をモックしたクライアントのテスト
- `tools/azspeech/config.example.toml` — グローバル設定の見本（キーは空）
- `tools/azspeech/README.md` / `AGENTS.md` / `CLAUDE.md`

### 変更

- `pyproject.toml` / `uv.lock` — workspace メンバーに `tools/azspeech` を追加

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                                                           | 理由                                                                                                                                                               |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| キーはグローバル設定と環境変数からだけ読む。プロジェクト設定にキーがあれば、黙って無視せずエラーで止める                                                                                                                                                                                                                                       | `tool-conventions.md` の規約。リポジトリにキーが入る経路を作らない                                                                                                 |
| 429 と 5xx は、`Retry-After`（無ければ指数バックオフ）で数回リトライしてから失敗にする。リトライは `client.py` に置く                                                                                                                                                                                                                          | 標準の声の 429 は、クォータ（S0 は 30 TPS）ではなくその声のバックエンド容量不足でも返る。ドキュメントに `Retry-After` の記載は無いので、無い前提でバックオフを持つ |
| 合成は `POST https://{region}.tts.speech.microsoft.com/cognitiveservices/v1`、声の一覧は `GET https://{region}.tts.speech.microsoft.com/cognitiveservices/voices/list`。認証は `Ocp-Apim-Subscription-Key` にキーを直接付ける。`Content-Type: application/ssml+xml`・`X-Microsoft-OutputFormat`・`User-Agent: azspeech/<version>` を必ず付ける | キーはどのエンドポイント形式でも効き、STS トークンへの交換が要らない（Step1）                                                                                      |
| 400 の応答本文を、そのまま標準エラーに出す                                                                                                                                                                                                                                                                                                     | SSML の誤りの理由を利用者と AI が読めるようにする                                                                                                                  |
| `say` の入力はテキスト（引数か標準入力）か `--ssml <file>`。声は `--voice`、速さ・高さ・スタイルは任意のフラグ                                                                                                                                                                                                                                 | 1 話者の簡単な用途と、SSML を直接書く細かい用途の両方を賄う                                                                                                        |
| 出力形式は拡張子から決める: `.mp3` → `audio-24khz-96kbitrate-mono-mp3`、`.wav` → `riff-24khz-16bit-mono-pcm`。既定は mp3。`--format` で生の形式名も渡せる                                                                                                                                                                                      | 利用者が形式名を覚えなくて済む。Azure の mp3 は固定ビットレートだけで、Step4 の連結にも都合がよい                                                                  |
| HD 音声（声の名前に `:DragonHD` を含む）に `--style`・`--rate`・`--pitch` を指定したら、合成前にエラーにする                                                                                                                                                                                                                                   | DragonHD は `express-as`・`prosody` に対応せず、Omni も `prosody` に対応しない。ja-JP ではスタイルも効かない（英語の内容だけ）。黙って無視されると気づけない       |
| 音声が 10 分を超えそうな入力は警告する（`WordsPerMinute` からの概算）                                                                                                                                                                                                                                                                          | 10 分を超えた分は黙って切り捨てられる                                                                                                                              |
| 成功時は書き出したファイルの絶対パスだけを標準出力に出す                                                                                                                                                                                                                                                                                       | `tav` と同じく、AI が後続処理でパスを拾いやすい                                                                                                                    |
| `voices` の一覧はキャッシュしない。`dialogue` のたびに一覧 API を 1 回呼ぶ                                                                                                                                                                                                                                                                     | 課金は合成した文字数だけで、一覧は対象外。S0 のレートなら 1 回増えても問題にならない。キャッシュの無効化を考えずに済む                                             |

- 合成した課金文字数の概算（`<speak>`・`<voice>` 以外のマークアップを含み、漢字は 1 字 2 文字）を標準エラーに出す。
- `config.example.toml` はグローバル設定（`~/.config/azspeech/`）の見本でリポジトリ内に実体を置かないので、`registry/local-configs.yaml` には載せない（同ファイル冒頭のコメントの方針）。

## ルール更新ポイント

- `tools/azspeech/README.md`（新規）: セットアップ（Step2 のリソースとキーの設定）、`voices`・`say` の使い方、出力先、設定の解決順

## 進め方

- **実行主体**: メインエージェント。テストは HTTP をモックして書き、実際の合成は Step2 のリソースができてから 1 回確認する。
- **TODO化**: (1) パッケージの骨格と設定・テスト、(2) クライアントと `voices`、(3) `say` と README、の 3 項目。それぞれ `tools/` でコミットする。
