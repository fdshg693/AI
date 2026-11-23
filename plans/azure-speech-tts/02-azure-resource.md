---
type: Plan Step
status: implemented
---

# Step2: Speech リソースの IaC と作成手順

> [01-research-azure-speech.md](01-research-azure-speech.md) の調査結果（リソース型・リージョン・価格レベル・soft delete）を前提にする。

## 実行中に判明した変更

- Step1 の結果で、リージョンの既定を `southeastasia`、価格レベルの既定を `S0` に変え、purge は provider の設定に任せる形にした（決定事項の表を更新）。
- 実装（2026-11-23）: TODO(1) を完了（`terraform validate`・`fmt -check` 通過）。プランからの差分は次のとおり。
  - `set-cli-key` はシェルのパイプではなく `scripts/set_cli_key.py`（標準ライブラリだけ、`uv run --no-project`）にした。`terraform output -json` でリソース名を読み、`az ... keys list` の結果をメモリ上で受けて設定ファイル（権限 600）のトップレベル `key`・`region`・`endpoint` だけを置き換える。Windows（PowerShell）と macOS（sh）で同じレシピが動くようにするため。`--key-name key2`・`--config` を受ける
  - justfile は `infra/ai-logs` の Git Bash 固定ではなく、規約どおり `set windows-shell := powershell` と `mise exec --` にした。`tf-validate`・`info`（キー無しの出力表示）を足した
  - `infra/azure-speech/.gitignore` で tfvars・state・`.terraform/` を除外。`.terraform.lock.hcl` は `infra/ai-logs` の前例に合わせてコミットし、`windows_amd64`・`darwin_arm64`・`linux_amd64` のハッシュを入れた
  - provider は `resource_provider_registrations = "none"`（ai-logs と同じ）。`Microsoft.CognitiveServices` が未登録なら手で登録する手順を README に書いた
  - `infra/AGENTS.md` の「各基盤の運用詳細」にも azure-speech の README を足した
- 実機（2026-11-23）: TODO(2) を完了。ユーザー確認のうえ、今の `az login` のサブスクリプションに `rg-azspeech`／`azspeech-seiwan`（`southeastasia`・`S0`）を作り、`just set-cli-key` で `~/.config/azspeech/config.toml`（権限 600）に書いた。`Microsoft.CognitiveServices` は登録済みだった。そのキーで `GET https://southeastasia.tts.speech.microsoft.com/cognitiveservices/voices/list` が HTTP 200 を返し（1,034 声）、ja-JP は Standard 7・`MasaruMultilingualNeural`・DragonHD 2（`Nanami`・`Masaru`）の 10 声。Step1 の一覧と一致する。DragonHDOmni・MAI-Voice-2-Flash の ja-JP は一覧に無い

## やること

- `infra/azure-speech/` に、専用のリソースグループと Speech リソース（`azurerm_cognitive_account`、`kind = "SpeechServices"`）を作る Terraform を置く。
- 同じフォルダに `justfile` を置き、init・plan・apply・destroy（provider の設定で purge まで行う）と、キーを画面に出さずに CLI のグローバル設定へ書き込むレシピを用意する。
- ユーザーの確認を取ってから実際に作成し、キーを設定する。

## 読むべきファイル・実行推奨Grep

**`infra/` の既存の Terraform と justfile の形に揃えるため（優先度: 高）**

- 読む: `infra/ai-logs/terraform/archive/`（`main.tf`・`provider.tf`・`variables.tf`・`terraform.tfvars.example`） — azurerm のプロバイダ設定、ローカル state、tfvars の持ち方
- 読む: `infra/ai-logs/justfile` — レシピの名前と `terraform -chdir=` の書き方、冒頭の cwd コメント
- 読む: `maintenance/docs/justfile-conventions.md` — `set windows-shell`・`default` レシピ・mise 経由の規約
- 読む: ルートの `justfile` の `azure-set-github-secret` — キーを画面に出さずにパイプで渡す書き方

**置き場所とサブモジュールの規約を確認するため（優先度: 中）**

- 読む: `infra/README.md`・`infra/AGENTS.md` — `infra/` に置くものの範囲と、README の書き方
- 読む: `registry/local-configs.yaml` の `infra/ai-logs/terraform/...` の項目 — tfvars の宣言の仕方
- 読む: `maintenance/docs/repo-layout.md` の「サブモジュール」節 — `infra/` の中でコミットしてからポインタを更新する手順

## 触るファイル

### 新規

- `infra/azure-speech/terraform/main.tf`・`provider.tf`・`variables.tf`・`outputs.tf` — リソースグループ（例: `rg-azspeech`）と Speech リソース。変数は名前・リージョン（既定 `southeastasia`）・価格レベル（既定 `S0`）・サブスクリプション ID。`provider.tf` の `features` に `cognitive_account { purge_soft_delete_on_destroy = true }` を明示する
- `infra/azure-speech/terraform/terraform.tfvars.example` — サブスクリプション ID などの見本
- `infra/azure-speech/justfile` — `tf-init`・`tf-plan`・`tf-apply`・`tf-destroy`・`set-cli-key`（キーを `~/.config/azspeech/config.toml` に書き込む）
- `infra/azure-speech/README.md` — 作成・キー設定・削除の手順、S0 を既定にした理由と F0 に下げる場合の制約、HD 音声のためのリージョン、課金文字数（漢字は 2 文字）と soft delete の注意
- `infra/azure-speech/AGENTS.md` / `CLAUDE.md` — `@./README.md` / `@./AGENTS.md` の 1 行

### 変更

- `infra/README.md` — 冒頭文はすでに「Terraform」を含むので変えず、「中身」に `azure-speech` を追加
- `registry/local-configs.yaml` — `infra/azure-speech/terraform/terraform.tfvars` とその example を宣言（アンブレラ側の変更）
- `maintenance/docs/justfile-conventions.md` — justfile の一覧に `infra/azure-speech/justfile` を追加

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                            | 理由                                                                                                                                                                                                       |
| ----------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| IaC は Bicep ではなく Terraform（azurerm）、state はローカル                                                                                    | `infra/README.md` は「Docker 構成・Terraform」の置き場で、Bicep は公開サイト専用と書いている。`infra/ai-logs/terraform/archive/` が azurerm＋ローカル state の前例                                         |
| レシピはルートの `justfile` ではなく `infra/azure-speech/justfile` に置く                                                                       | `infra/ai-logs` と同じく、`infra/` だけを開いても使えるようにする。ルートの Azure レシピは公開サイト専用                                                                                                   |
| リソースグループは専用（`rg-azspeech`）にし、ルートの `azure_resource_group`（`rg-ai-skill-catalog`、公開サイト用）を流用しない                 | 削除で公開サイトを巻き込まないため。`tf-destroy` が消すのはこの state のリソースだけ                                                                                                                       |
| 価格レベルの既定は S0（ユーザー確認済み、2026-11-23）。F0 は変数で選べるようにする                                                              | F0 では fast / batch transcription が使えず、HD 音声が F0 で使えるかも公式に明記が無い。F0 にすると TTS は Neural 50 万文字 / 月まで無料で、超えると課金されずに止まる                                     |
| リージョンの既定は `southeastasia`（ユーザー確認済み、2026-11-23）                                                                              | 日本語の HD 音声（`ja-JP-Nanami:DragonHDLatestNeural` など）は `japaneast` で使えない。`southeastasia` は Neural・HD・fast transcription がそろう                                                          |
| キーは Terraform の出力に出さず、`az cognitiveservices account keys list` の結果をパイプで設定ファイルに書く。画面には出さない                  | エージェントがレシピを実行したときに、キーが会話ログに残らないようにするため                                                                                                                               |
| purge は `az cognitiveservices account purge` を呼ばず、azurerm provider の `purge_soft_delete_on_destroy = true`（既定値だが明示する）に任せる | 削除後は soft delete で残り 48 時間同じ名前で作れない。provider が destroy 時に purge する。purge にはサブスクリプション スコープの Contributor などが要るので、失敗したときの手動コマンドを README に書く |
| state（`terraform.tfstate`）は gitignore し、README に「キーが平文で入る」と書く                                                                | `azurerm_cognitive_account` は `primary_access_key` を属性に持ち、ローカル state に平文で残る                                                                                                              |
| `custom_subdomain_name` を最初から付ける                                                                                                        | 後から Entra ID 認証を足すときに必要で、作成後に付けるとエンドポイントが変わる                                                                                                                             |
| 実際の apply と destroy は、実行前にユーザーへ確認する                                                                                          | 課金・リソース作成を伴う外向きの操作のため                                                                                                                                                                 |

- `az` CLI のログインはユーザー側の前提にする。サブスクリプション ID は tfvars で明示する。
- `custom_subdomain_name` は作成後に付けると作り直しになる（azurerm のドキュメント）。STT の fast transcription もリソースのエンドポイント（`https://{name}.cognitiveservices.azure.com`）を使う。
- エージェントに `az cognitiveservices account keys list` を直接実行させない（README と `infra/azure-speech/AGENTS.md` に書く）。

## ルール更新ポイント

- `infra/azure-speech/README.md`（新規）: 上の「決定事項」の内容と、作ったリソースの消し方
- `infra/azure-speech/AGENTS.md`（新規）: `@./README.md` の後に「キーを画面に出すコマンドを実行しない」規約だけ書く
- `infra/README.md`（変更）: 「中身」に 1 行追加
- `maintenance/docs/justfile-conventions.md`（変更）: justfile の一覧に 1 つ追加

## 進め方

- **実行主体**: メインエージェント。apply の実行はユーザーの確認後。
- **TODO化**: (1) Terraform・justfile・README を書いて `terraform validate` で検証し、`infra/` でコミットしてアンブレラで `local-configs.yaml` とポインタを更新、(2) ユーザー確認後に apply して `set-cli-key` でキーを設定、の 2 項目。
