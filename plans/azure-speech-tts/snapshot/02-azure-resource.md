---
type: Plan Step
status: planning-breakdown
---

# Step2: Speech リソースの IaC と作成手順

> [01-research-azure-speech.md](01-research-azure-speech.md) の調査結果（リソース型・リージョン・価格レベル・soft delete）を前提にする。

## やること

- `infra/azure-speech/` に、専用のリソースグループと Speech リソース（`azurerm_cognitive_account`、`kind = "SpeechServices"`）を作る Terraform を置く。
- 同じフォルダに `justfile` を置き、init・plan・apply・destroy（purge を含む）と、キーを画面に出さずに CLI のグローバル設定へ書き込むレシピを用意する。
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

- `infra/azure-speech/terraform/main.tf`・`provider.tf`・`variables.tf`・`outputs.tf` — リソースグループ（例: `rg-azspeech`）と Speech リソース。変数は名前・リージョン・価格レベル（既定 F0）・サブスクリプション ID
- `infra/azure-speech/terraform/terraform.tfvars.example` — サブスクリプション ID などの見本
- `infra/azure-speech/justfile` — `tf-init`・`tf-plan`・`tf-apply`・`tf-destroy`（purge まで）・`set-cli-key`（キーを `~/.config/azspeech/config.toml` に書き込む）
- `infra/azure-speech/README.md` — 作成・キー設定・削除の手順、F0/S0 の選び方、費用と soft delete の注意
- `infra/azure-speech/AGENTS.md` / `CLAUDE.md` — `@./README.md` / `@./AGENTS.md` の 1 行

### 変更

- `infra/README.md` — 冒頭文はすでに「Terraform」を含むので変えず、「中身」に `azure-speech` を追加
- `registry/local-configs.yaml` — `infra/azure-speech/terraform/terraform.tfvars` とその example を宣言（アンブレラ側の変更）
- `maintenance/docs/justfile-conventions.md` — justfile の一覧に `infra/azure-speech/justfile` を追加

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| IaC は Bicep ではなく Terraform（azurerm）、state はローカル | `infra/README.md` は「Docker 構成・Terraform」の置き場で、Bicep は公開サイト専用と書いている。`infra/ai-logs/terraform/archive/` が azurerm＋ローカル state の前例 |
| レシピはルートの `justfile` ではなく `infra/azure-speech/justfile` に置く | `infra/ai-logs` と同じく、`infra/` だけを開いても使えるようにする。ルートの Azure レシピは公開サイト専用 |
| リソースグループは専用（`rg-azspeech`）にし、ルートの `azure_resource_group`（`rg-ai-skill-catalog`、公開サイト用）を流用しない | 削除で公開サイトを巻き込まないため。`tf-destroy` が消すのはこの state のリソースだけ |
| 価格レベルの既定は F0（無料）。超えたら S0 に上げる変数にする | 個人用途なら無料枠で収まる見込み。F0 はサブスクリプションに 1 つまでの制約があるかを Step1 で確認し、README に書く |
| キーは Terraform の出力に出さず、`az cognitiveservices account keys list` の結果をパイプで設定ファイルに書く。画面には出さない | エージェントがレシピを実行したときに、キーが会話ログに残らないようにするため |
| `tf-destroy` は削除後に `az cognitiveservices account purge` まで行う | Cognitive Services は削除後も soft delete で残り、同じ名前と F0 の枠をしばらく占める |
| `custom_subdomain_name` を最初から付ける | 後から Entra ID 認証を足すときに必要で、作成後に付けるとエンドポイントが変わる |
| 実際の apply と destroy は、実行前にユーザーへ確認する | 課金・リソース作成を伴う外向きの操作のため |

- `az` CLI のログインはユーザー側の前提にする。サブスクリプション ID は tfvars で明示する。
- HD 音声が特定リージョンでしか使えない場合、リージョンの既定値は Step1 の結果で決める。
- エージェントに `az cognitiveservices account keys list` を直接実行させない（README と `infra/azure-speech/AGENTS.md` に書く）。

## ルール更新ポイント

- `infra/azure-speech/README.md`（新規）: 上の「決定事項」の内容と、作ったリソースの消し方
- `infra/azure-speech/AGENTS.md`（新規）: `@./README.md` の後に「キーを画面に出すコマンドを実行しない」規約だけ書く
- `infra/README.md`（変更）: 「中身」に 1 行追加
- `maintenance/docs/justfile-conventions.md`（変更）: justfile の一覧に 1 つ追加

## 進め方

- **実行主体**: メインエージェント。apply の実行はユーザーの確認後。
- **TODO化**: (1) Terraform・justfile・README を書いて `terraform validate` で検証し、`infra/` でコミットしてアンブレラで `local-configs.yaml` とポインタを更新、(2) ユーザー確認後に apply して `set-cli-key` でキーを設定、の 2 項目。
