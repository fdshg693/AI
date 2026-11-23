---
type: Plan Step
status: planning-breakdown
---

# Step3: `azspeech` CLI の土台（設定・REST クライアント・`voices`・`say`）

> [01-research-azure-speech.md](01-research-azure-speech.md) の調査結果（REST の仕様・出力形式・上限）を前提にする。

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
- `tools/azspeech/azspeech_core/config.py` — レイヤー設定（環境変数 → プロジェクト設定 `.azspeech.toml` → グローバル設定 → 既定値）
- `tools/azspeech/azspeech_core/client.py` — TTS の合成と声の一覧の REST 呼び出し、エラーの変換
- `tools/azspeech/azspeech_core/ssml.py` — テキストを SSML に包む処理とエスケープ（Step4 でも使う）
- `tools/azspeech/azspeech_core/output.py` — 出力先の決定と書き出し
- `tools/azspeech/tests/` — 設定の解決、SSML 生成、HTTP をモックしたクライアントのテスト
- `tools/azspeech/config.example.toml` — グローバル設定の見本（キーは空）
- `tools/azspeech/README.md` / `AGENTS.md` / `CLAUDE.md`

### 変更

- `pyproject.toml` / `uv.lock` — workspace メンバーに `tools/azspeech` を追加

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| キーはグローバル設定と環境変数からだけ読む。プロジェクト設定にキーがあれば、黙って無視せずエラーで止める | `tool-conventions.md` の規約。リポジトリにキーが入る経路を作らない |
| 429 と 5xx は、`Retry-After`（無ければ指数バックオフ）で数回リトライしてから失敗にする。リトライは `client.py` に置く | F0 はレートが低く、Step4 の分割合成は連続でリクエストする |
| `say` の入力はテキスト（引数か標準入力）か `--ssml <file>`。声は `--voice`、速さ・高さ・スタイルは任意のフラグ | 1 話者の簡単な用途と、SSML を直接書く細かい用途の両方を賄う |
| 出力形式は拡張子（`.mp3` / `.wav`）から `X-Microsoft-OutputFormat` を決め、既定は mp3 | 利用者が形式名を覚えなくて済む |
| 成功時は書き出したファイルの絶対パスだけを標準出力に出す | `tav` と同じく、AI が後続処理でパスを拾いやすい |
| `voices` の一覧をキャッシュするか（1 日程度）は Step1 の結果で決める | 一覧 API の呼び出しが課金・レートの対象かで判断する。Step4 は合成前にスタイルを一覧と照合するので、キャッシュしない場合は `dialogue` のたびに一覧 API を 1 回呼ぶ |

- 合成した文字数を出力の付記（標準エラー）に出し、無料枠の消費を把握できるようにするかは実装時に判断する。
- `config.example.toml` はグローバル設定（`~/.config/azspeech/`）の見本でリポジトリ内に実体を置かないので、`registry/local-configs.yaml` には載せない（同ファイル冒頭のコメントの方針）。

## ルール更新ポイント

- `tools/azspeech/README.md`（新規）: セットアップ（Step2 のリソースとキーの設定）、`voices`・`say` の使い方、出力先、設定の解決順

## 進め方

- **実行主体**: メインエージェント。テストは HTTP をモックして書き、実際の合成は Step2 のリソースができてから 1 回確認する。
- **TODO化**: (1) パッケージの骨格と設定・テスト、(2) クライアントと `voices`、(3) `say` と README、の 3 項目。それぞれ `tools/` でコミットする。
