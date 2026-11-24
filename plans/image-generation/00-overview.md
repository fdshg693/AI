---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research.md](01-research.md) — 画像生成 API（プロバイダ・パラメーター・料金）と、Claude が画像を読むときのトークン計算・Claude Code の Read の挙動の事前調査
- [x] [02-cli-core.md](02-cli-core.md) — `imagegen` CLI の土台（設定・プロバイダ層・`generate`・出力とメタデータ）
- [x] [03-preview-and-token-estimate.md](03-preview-and-token-estimate.md) — 目視用の縮小版、トークン量の推定、スライド向けの後処理（`inspect` サブコマンドを含む）
- [x] [04-batch-and-edit.md](04-batch-and-edit.md) — 1 デッキ分をスタイルを揃えて作る `batch` と、参照画像を使う編集・再生成
- [x] [05-skill-and-registration.md](05-skill-and-registration.md) — 画像の作り方と「読み方」を教えるスキルと、`repo-tools.yaml`・索引・ドキュメントへの登録

# 画像生成ツール・スキル 実装プラン - 概要

## 要件

- AI（Claude Code など）が HTML でスライドや資料を作るときに、画像生成モデルを呼び出して、指定したパスに画像ファイルを書き出せるようにする。
- 画質・サイズ・アスペクト比・形式・背景の透過などのパラメーターを、CLI のオプションで細かく指定できる。
- 対になるスキルは、画像の作り方だけでなく**読み方**も教える。高解像度の画像をうっかり Read してトークンを大量に消費しないよう、目視用の縮小版を読む・品質確認はサブエージェントに任せる、などの手順を持たせる。
- 生成時に、その画像（と縮小版）を Claude が読んだときのトークン量を自動で推定して出力する。

## 実装ステップ

1. [01-research.md](01-research.md) — 候補プロバイダの API・パラメーター・料金・制約を比べ、OpenAI + Gemini に決めた。Claude の画像トークンの式と縮小の規則、Claude Code の Read の挙動を確定した（完了）
2. [02-cli-core.md](02-cli-core.md) — `tools/llm/imagegen/` に Python（uv）の CLI を作る。レイヤー設定、プロバイダの差を吸収する層、`generate`（プロンプト → 画像ファイル）、メタデータのサイドカー JSON と標準出力の JSON まで
3. [03-preview-and-token-estimate.md](03-preview-and-token-estimate.md) — 生成と同時に目視用の縮小版を作り、元画像と縮小版それぞれの推定トークン量を出す。スライド向けのリサイズ・トリミング・形式変換。既存の画像にも使える `inspect`
4. [04-batch-and-edit.md](04-batch-and-edit.md) — YAML の仕様から複数枚をスタイルを揃えて作る `batch`（`--dry-run` で費用とトークンの見積もり）と、参照画像を渡す `--ref`（両プロバイダ）・マスクの `--mask`（OpenAI のみ）
5. [05-skill-and-registration.md](05-skill-and-registration.md) — `tools/_plugin/my-tools/skills/imagegen-cli/` にスキルを作り、`registry/repo-tools.yaml`・`tools/README.md` などに登録する

Step2 は Step1 の後。Step3 は Step2 の後（縮小とトークン推定の関数自体は Step2 と並行して書ける）。Step4 は Step3 の後、Step5 は Step4 の後。Step4 の編集は、両プロバイダが参照画像に対応していると Step1 で分かったので残す。

## 主要な決定事項

| 決定                                                                                                                                                                                                                | 理由                                                                                                                                                                                  |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| プロバイダは **OpenAI（Image API）と Gemini（Interactions API）を直接呼ぶ**（Step1 の比較のうえユーザーが選択。OpenRouter は不採用）。既定は OpenAI                                                                 | OpenAI は透過・`WxH` の自由指定・圧縮率・マスク編集まで細かく指定できる。Gemini は 1K で 1 枚 $0.034 からと安く、参照画像を最大 14 枚使える。両方を持つことで用途で使い分けられる     |
| CLI はプロバイダの差を 1 つの層（アダプター）で吸収する。片方に無い指定（Gemini の透過・品質・マスクなど）は呼ぶ前にエラーにし、寸法の違い（OpenAI は `WxH`、Gemini はアスペクト比 × 段階）は変換と後処理で吸収する | オプションの意味をプロバイダ共通に揃え、黙って指定を無視しない                                                                                                                        |
| CLI は Python（uv）で書く。名前は `imagegen`、置き場所は `tools/llm/imagegen/`                                                                                                                                      | 縮小・トリミング・形式変換に Pillow が使える。`azspeech`・`tav` と同じ uv workspace の形に揃う。`maintenance/docs/tools-directory-layout.md` で「AI モデルを呼び出すツール」は `llm/` |
| 生成のたびに、元画像に加えて目視用の縮小版（既定は長辺 768 px の JPEG / WebP、16:9 で約 450 トークン）を書き出す。`--no-preview` で止められる                                                                       | スキルで「元画像は読まず、縮小版だけを読む」を守らせるための前提。縮小版が毎回あれば、AI が自分で縮小する手間も、うっかり元画像を読む理由も無くなる                                   |
| トークン推定は、Claude の画像トークンの式（`ceil(w/28)×ceil(h/28)`）と段階ごとの上限（Claude 4.7 以降は長辺 2,576 px・4,784 トークン）による縮小規則を CLI に持たせ、API を呼ばずに計算する                         | 画像のトークン量は寸法だけで決まり、公式の参照実装がある。規則が変わったら表を直せば済む                                                                                              |
| 標準出力は 1 行の JSON（パス・縮小版のパス・寸法・バイト数・推定トークン・概算費用）。同じ内容と生成時のプロンプト・パラメーターを `<name>.json` のサイドカーにも書く                                               | AI が画像そのものを読まずに、何を作ったか・どれだけのトークンになるかを把握できる。サイドカーがあれば、同じ条件での再生成や差分の指示もできる                                         |
| 生成モデルに画像内の文字を描かせない方針をスキルで勧める（見出し・ラベルは HTML 側で書く）                                                                                                                          | 画像生成モデルの文字は崩れやすく、直すたびに再生成と費用がかかる。HTML の文字は検索・修正・翻訳がしやすい                                                                             |
| 費用の上限（`--max-cost`）と、枚数の多い `batch` の `--dry-run` を用意する                                                                                                                                          | 高画質の画像は 1 枚あたりの単価が高く、AI が繰り返し再生成すると費用がかさむ                                                                                                          |
| キーはレイヤー設定のグローバル設定（`~/.config/imagegen/config.toml`）と各プロバイダの標準の環境変数（`OPENAI_API_KEY`・`GEMINI_API_KEY`）で渡す                                                                    | `maintenance/docs/tool-conventions.md` の「設定の置き場所の選び方」で、インストールして使う CLI の新規実装はレイヤー設定を推奨                                                        |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/llm/imagegen/`（`pyproject.toml`・`imagegen_cli.py`・`imagegen_core/`・`tests/`・`config.example.toml`・`README.md`・`AGENTS.md`/`CLAUDE.md`）
- `tools/llm/imagegen/examples/batch.example.yaml`
- `tools/_plugin/my-tools/skills/imagegen-cli/`（`SKILL.md`・`README.md`・目的別の本文）

### 変更

- `pyproject.toml` / `uv.lock`（workspace メンバーに `tools/llm/imagegen` を追加）
- `registry/repo-tools.yaml`、`tools/README.md`、`maintenance/docs/tools-directory-layout.md`（`llm/` の例に追加）
- `docs/integrations/cli-tools.md`・`docs/integrations/justfile`（`*-local`／`*-git` のレシピ）
- `tools/_plugin/my-tools/skills/CATALOG.md` などスキル追加で再生成されるもの（lefthook の生成に任せる）

## ルール更新ポイント

- `tools/llm/imagegen/README.md`（Step2・3・4, 新規）: セットアップ（キー）、サブコマンド、出力ファイル（元画像・縮小版・サイドカー）、トークン推定の根拠と更新方法、費用の注意
- `tools/README.md`（Step5, 変更）: `llm/` に `imagegen` を追加
- `maintenance/docs/tools-directory-layout.md`（Step5, 変更）: `llm/` の例の列挙に `imagegen` を足す
- `tools/_plugin/my-tools/skills/imagegen-cli/README.md`（Step5, 新規）: スキルの設計意図と、トークン規則・プロバイダが変わったときに見直す箇所

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- **コミット**: `tools/` はサブモジュール。各ステップの終わりにサブモジュール内でコミットし、アンブレラでポインタを更新する 2 段階で行う（`maintenance/plugin/skills/committing/SKILL.md`）。
- **プロバイダの決定**と、課金を伴う実機での生成は、実行前にユーザーの確認を取る。
- Step1 が終わったら各ステップの決定事項を更新し、サブエージェントのプランレビューを 1 回受けてから `snapshot/` を取る（`plans/guides/plan-writing.md`）。

## 実行中に判明した変更

- 2026-11-24: Step1 完了。プロバイダを OpenAI + Gemini に確定し、主要な決定事項（プロバイダ・アダプター・縮小版の既定・トークン推定・キー）と Step2〜5 の本文を更新。詳細は [progress/01-research-results.md](progress/01-research-results.md)。
- 2026-11-24: Step4 完了。`batch`・`generate --ref`／`--mask` を実装。書き出しを `runner.py` に共通化し、参照画像の入力費用（概算）を見込みに追加。詳細は [04-batch-and-edit.md](04-batch-and-edit.md) の「実行中に判明した変更」。
- 2026-11-24: Step5 完了。スキル `imagegen-cli` を作り、`imagegen` を `release: true` で登録した。試用の指摘で読み方の基準を明確にした。CLI 側の課題 2 件は未対応。詳細は [05-skill-and-registration.md](05-skill-and-registration.md)、完了記録は [progress/99-completion.md](progress/99-completion.md)。
