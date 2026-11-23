---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-azure-speech.md](01-research-azure-speech.md) — Azure AI Speech（TTS の REST API・上限・日本語の声と表現・料金・STT との共通性）の事前調査
- [x] [02-azure-resource.md](02-azure-resource.md) — Speech リソースの IaC（Terraform）と作成・キー設定・削除の手順
- [x] [03-cli-core.md](03-cli-core.md) — `azspeech` CLI の土台（設定・REST クライアント・`voices`・`say`）
- [x] [04-dialogue.md](04-dialogue.md) — 対話台本（話者ごとに声を割り当てる）から 1 本の音声ファイルを作る `dialogue` サブコマンド
- [x] [05-skill-and-registration.md](05-skill-and-registration.md) — AI 向けの使い方スキルと、`repo-tools.yaml`・索引・ドキュメントへの登録

# 音声合成ツール・スキル（Azure AI Speech） 実装プラン - 概要

## 要件

- AI がスキルの手順に従い、テキストを音声ファイル（mp3 / wav）に変換できるようにする。
- 話者ごとに声（と話し方のスタイル・速さ）を割り当てて、対話文を自然な 1 本の音声にできるようにする。
- クラウドサービスは、将来の音声認識（文字起こし・話者分離）も同じサービスで賄えること。AWS・Azure・OpenAI のような、このリポジトリでも使っている有名なサービスであること。

## 実装ステップ

1. [01-research-azure-speech.md](01-research-azure-speech.md) — TTS の REST API と上限、日本語の声・スタイル・HD 音声、出力形式、料金と無料枠、認証方式、STT（fast transcription・話者分離）が同じリソース・同じ認証で使えるかを確認する
2. [02-azure-resource.md](02-azure-resource.md) — `infra/azure-speech/` に専用リソースグループと Speech リソースの Terraform、justfile を置き、作成・キー設定・削除（purge）の手順を書く
3. [03-cli-core.md](03-cli-core.md) — `tools/azspeech/` に Python（uv）の CLI を作る。声の一覧（`voices`）と、1 話者のテキスト・SSML の合成（`say`）まで
4. [04-dialogue.md](04-dialogue.md) — YAML の対話台本（`cast` で話者→声を割り当て、`lines` にセリフ）を SSML に変換して 1 本の音声にする。上限を超える台本は分割して合成し、つなぐ
5. [05-skill-and-registration.md](05-skill-and-registration.md) — `tools/_plugin/my-tools/skills/azspeech-cli/` に、声の選び方と台本の書き方を教えるスキルを作り、`registry/repo-tools.yaml`・`tools/README.md` などに登録する

Step2 と Step3 は Step1 完了後に並行できる。Step3 の実機確認と README のセットアップ節は Step2 の完了後に仕上げる（Step3 の単体テストはリソース無しで進められる）。Step4 は Step3 の後、Step5 は Step4 の後。

## 主要な決定事項

| 決定                                                                                                                                                       | 理由                                                                                                                                                                                                                                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| サービスは Azure AI Speech にする（ユーザー確認済み、2026-11-23）                                                                                          | 日本語の声が多く（ja-JP の Neural・HD 音声）、1 つの SSML に複数の `<voice>` を並べて対話を 1 回で合成できる。音声認識・話者分離も同じリソース・同じキーで使える。常設の無料枠（F0）がある（ただし今回は S0 で始める）。OpenAI は日本語向けの声が少なく `gpt-4o-mini-tts` は 2027-01-06 に廃止予定、AWS Polly は日本語の声が数種類で、認識は別サービスの Transcribe になる |
| CLI は Python（uv）で書く（ユーザー確認済み、2026-11-23）                                                                                                  | `aim`・`tav-cli` と同じ uv workspace の形に揃えられる                                                                                                                                                                                                                                                                                                                      |
| Speech SDK ではなく REST API を `httpx` で呼ぶ（Step1 で確定）                                                                                             | ファイルへの書き出しが目的なので、SDK でしか使えないイベントやストリーミングが要らない。キーを `Ocp-Apim-Subscription-Key` に直接付けられる。ネイティブライブラリを含む SDK を避けると依存が軽い。将来の STT も fast transcription の REST API（同じキー）で書ける                                                                                                         |
| CLI 名は `azspeech`、置き場所は `tools/azspeech/`（カテゴリに入れない）。サブコマンドで機能を足す（今回は `voices`・`say`・`dialogue`、将来 `transcribe`） | 将来の音声認識を同じ CLI・同じ設定・同じリソースに載せるため、名前を TTS に限定しない。既存カテゴリ（`llm/` はモデル呼び出し）のどれにも当てはまらない                                                                                                                                                                                                                     |
| 対話は「YAML 台本 → SSML（複数の `<voice>`）」に変換して合成する。AI には SSML を直接書かせず、台本を書かせる                                              | SSML のエスケープや名前空間の誤りを CLI 側で吸収でき、スキルの説明も台本の書き方だけで済む。SSML を直接渡す経路（`say --ssml`）は細かい制御用に残す                                                                                                                                                                                                                        |
| Speech リソースは専用リソースグループに置き、Terraform（azurerm、ローカル state）と justfile を `infra/azure-speech/` に置く                               | `maintenance/docs/repo-layout.md` の「置き場所の判定基準」で、ツールではないインフラ定義は `infra/<name>/`。`infra/` は Terraform の置き場で、`infra/ai-logs/terraform/archive/` が azurerm の前例。リソースは将来の STT と共有するので、ツールの中に閉じない                                                                                                              |
| リージョンは `southeastasia`、価格レベルは `S0`（ユーザー確認済み、2026-11-23）                                                                            | 日本語の HD 音声は `japaneast` で使えない。F0 では fast / batch transcription が使えず、HD が F0 で使えるかも明記が無い（Step1）                                                                                                                                                                                                                                           |
| 対話は multi-talker（`<mstts:dialog>`）を使わず、行ごとの `<voice>` を並べる                                                                               | multi-talker は en-US のみ（Step1）                                                                                                                                                                                                                                                                                                                                        |
| キーは画面に出さず、レシピがパイプで CLI のグローバル設定に書き込む                                                                                        | エージェントが実行したときに、キーが会話ログに残らないようにするため                                                                                                                                                                                                                                                                                                       |
| キーとリージョンはレイヤー設定のグローバル設定（`~/.config/azspeech/config.toml`）と環境変数（`AZURE_SPEECH_KEY`・`AZURE_SPEECH_REGION`）で渡す            | `maintenance/docs/tool-conventions.md` の「設定の置き場所の選び方」で、インストールして使う CLI の新規実装はレイヤー設定を推奨。出力先もプロジェクト設定で変えられる                                                                                                                                                                                                       |
| 出力の既定は git ルート基準の `temp/azspeech/`                                                                                                             | `tav` と同じく、gitignore 済みの `temp/` に書く                                                                                                                                                                                                                                                                                                                            |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `infra/azure-speech/`（`terraform/*.tf`・`terraform.tfvars.example`・`justfile`・`README.md`・`AGENTS.md`/`CLAUDE.md`）
- `tools/azspeech/`（`pyproject.toml`・`azspeech_cli.py`・`azspeech_core/`・`tests/`・`config.example.toml`・`README.md`・`AGENTS.md`/`CLAUDE.md`）
- `tools/azspeech/examples/dialogue.example.yaml`
- `tools/_plugin/my-tools/skills/azspeech-cli/`（`SKILL.md`・`README.md`・必要なら目的別の本文）

### 変更

- `pyproject.toml` / `uv.lock`（workspace メンバーに `tools/azspeech` を追加）
- `registry/repo-tools.yaml`、`registry/local-configs.yaml`、`tools/README.md`、`infra/README.md`
- `maintenance/docs/justfile-conventions.md`（justfile の一覧）
- `docs/integrations/cli-tools.md`・`docs/integrations/justfile`（`*-local`／`*-git` のレシピ）
- `tools/_plugin/my-tools/skills/CATALOG.md` などスキル追加で再生成されるもの（lefthook の生成に任せる）

## ルール更新ポイント

- `tools/azspeech/README.md`（Step3・4, 新規）: セットアップ（リソース・キー）、サブコマンド、台本の形式、出力先、無料枠と課金の注意
- `infra/azure-speech/README.md`（Step2, 新規）: リソースの作り方・消し方（purge）、価格レベル（S0 既定、F0 の制約）とリージョン（HD 音声）の選び方、キーの設定の仕方
- `infra/azure-speech/AGENTS.md`（Step2, 新規）: キーを画面に出すコマンドを実行しない規約
- `infra/README.md`（Step2, 変更）: 「中身」に `azure-speech` を追加
- `maintenance/docs/justfile-conventions.md`（Step2, 変更）: justfile の一覧に `infra/azure-speech/justfile` を追加
- `tools/README.md`（Step5, 変更）: 「カテゴリに入れていないツール」に `azspeech` を追加
- `maintenance/docs/tools-directory-layout.md`（Step5, 変更は不要の見込み）: カテゴリを新設しないので触らない。将来 STT 系のツールが増えたら `audio/` カテゴリを検討する

## 実行中に判明した変更

- Step1（2026-11-23）: リージョンを `southeastasia`、価格レベルを `S0` に決め、multi-talker を使わない判断を「主要な決定事項」に追加した。詳細は [01-research-azure-speech.md](01-research-azure-speech.md) の「調査結果」。
- Step2（2026-11-23）: IaC・justfile・README を作成（TODO(1)）。キー設定は Python スクリプト（`infra/azure-speech/scripts/set_cli_key.py`）で行う形にした。ユーザー確認のうえ `azspeech-seiwan`（`southeastasia`・`S0`）を作り、キーを CLI のグローバル設定に書いて声の一覧の取得まで確認した。詳細は [02-azure-resource.md](02-azure-resource.md) の「実行中に判明した変更」。
- Step3（2026-11-23）: `tools/azspeech/`（`voices`・`say`・`config`）を作り、ルートの uv workspace に足した。実機で mp3・wav・スタイル・HD 音声の合成を確認。Azure の mp3 は ID3・Xing ヘッダー無しの CBR だった（Step4 の連結に関係）。詳細は [03-cli-core.md](03-cli-core.md) の「実行中に判明した変更」。
- Step4（2026-11-23）: `dialogue`（台本の検証・`<voice>` のまとめ・行の境界での分割・mp3 のフレーム連結 / wav の連結・`--dry-run`）を作り、版数を 0.2.0 にした。実機で見本の台本の合成と、分割した場合の連結を確認。詳細は [04-dialogue.md](04-dialogue.md) の「実行中に判明した変更」。
- Step5（2026-11-23）: スキル `azspeech-cli`（`SKILL.md`・`dialogue.md`・`README.md`）を作り、`repo-tools.yaml`（`release: true`）・`tools/README.md`・`docs/integrations/cli-tools.md`・`justfile` に登録した。サブエージェントの試用で見つかった不足（子どもの声の代わり方など）を書き足した。詳細は [05-skill-and-registration.md](05-skill-and-registration.md) の「実行中に判明した変更」。

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- **コミット**: `tools/`・`infra/` はサブモジュール。各ステップの終わりにサブモジュール内でコミットし、アンブレラでポインタを更新する 2 段階で行う（`maintenance/plugin/skills/committing/SKILL.md`）。
- **Azure への実適用**（Step2 のデプロイ）は課金とリソース作成を伴うため、実行前にユーザーの確認を取る。
