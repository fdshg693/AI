---
type: Plan Step
status: planning-research
---

# Step5: AWS の Terraform とデプロイ workflow

## やること

- `site/openrouter-site/infra/` に Terraform で次を定義する（構成の細部は Step1 の調査結果で確定する）。
  - S3 バケット（非公開）。prefix `site/`（静的ファイル）と `data/`（スナップショット）を分ける
  - CloudFront ディストリビューション（OAC で S3 を参照、`*.cloudfront.net` で公開）。`data/` と静的ファイルでキャッシュポリシーを分ける
  - 定期更新 Lambda（Node・arm64）と EventBridge Scheduler（案: 6 時間ごと）。`core` で取得・正規化し、`data/models.json` を `Cache-Control` 付きで S3 に書く。取得失敗時は上書きしない
  - Lambda の IAM ロール（その prefix への PutObject だけ）、CloudWatch Logs の保持期間（短く）
  - AWS Budgets の月額アラート
  - GitHub Actions 用の OIDC プロバイダと IAM ロール（静的ファイルの同期・invalidation・Lambda コード更新だけ）
- `site/openrouter-site/refresher/` に Lambda のハンドラを書き、`core` ごと 1 ファイルにバンドルする。
- アンブレラに `.github/workflows/openrouter-site.yml` を作り、`main` への push（対象パスの変更時）でビルド→S3 同期→CloudFront invalidation→Lambda コード更新を行う。
- 初回は手元から次の順で準備し（ユーザー確認のうえ）、公開 URL を README に書く。
  1. state 用 S3 バケットを作る（`infra/bootstrap/` の小さな Terraform を local state で 1 回だけ apply するか、手で作る。Step1 の結果で決める）
  2. GitHub の OIDC プロバイダがアカウントに既にあるかを確認する。あれば `data` source で参照し、無ければ作る（重複作成はエラーになる）
  3. 本体を `terraform apply` する
  4. Lambda を 1 回手動で実行して `data/models.json` を置き、サイトで表示されることを確かめる

## 読むべきファイル

### 前例（優先度高）

- `.github/workflows/skill-site.yml` — アンブレラからサイトをデプロイする workflow の形（submodule の checkout、pnpm・mise のセットアップ）
- `site/skills-site/infra/` — IaC をサイトの隣に置く形と README の書き方
- `registry/local-configs.yaml` と `maintenance/docs/repo-layout.md` の「ローカル設定ファイル」— `terraform.tfvars` を example だけコミットする手順

### 調査結果

- [01-research-aws-and-api.md](01-research-aws-and-api.md) の「調査結果」— 料金プラン、Scheduler、state の置き場、OIDC

## 触るファイル

- `site/openrouter-site/infra/main.tf` / `variables.tf` / `outputs.tf` / `versions.tf`（新規）
- `site/openrouter-site/infra/terraform.tfvars.example`（新規）と `.gitignore`（`terraform.tfvars`・`.terraform/`・state）
- `site/openrouter-site/infra/README.md`（新規）— 初回 apply 手順、state の場所、壊し方（`terraform destroy`）
- `site/openrouter-site/refresher/package.json` / `src/handler.ts` / `tsup.config.ts`（新規）
- `site/openrouter-site/infra/bootstrap/`（新規・Step1 の結果次第）— state バケット
- `pnpm-workspace.yaml`（変更）— `site/openrouter-site/refresher` を追加
- `pnpm-lock.yaml`（変更）— `pnpm install` で更新
- `.github/workflows/openrouter-site.yml`（新規）
- `registry/local-configs.yaml`（変更）— `site/openrouter-site/infra/terraform.tfvars` を宣言
- アンブレラの `justfile`（変更）— `openrouter-site-plan` / `openrouter-site-deploy`（手元からの同期）

## 決定事項・注意点／落とし穴

- AWS のアカウント ID・ロール ARN などは `terraform.tfvars`（gitignore）と GitHub の Variables に置き、リポジトリに書かない。公開リポジトリなので secretlint の対象も確認する。
- OIDC ロールの信頼ポリシーは、このリポジトリの `main` ブランチ（と必要なら environment）に限定する。
- workflow の発火: アンブレラから見るとサブモジュールの中のパスは `paths` で拾えないので、`tools-site.yml` と同じく `site`・`tools` のポインタの変更と `workflow_dispatch` で発火させる。ジョブの最初で、前後のポインタ間に `site/openrouter-site/`・`tools/openrouter/`・`pnpm-lock.yaml` の差分があるかを `git diff` で調べ、無ければ以降を飛ばす（他のサイトやツールの変更のたびにデプロイしない）。
- S3 への静的ファイルの同期は `site/` prefix だけを対象にする。`--delete` を付けるときも、`data/` が消えないことをコマンドの対象範囲で保証する。
- workflow は `pnpm install --frozen-lockfile` で入れる。ロックの更新漏れは skills-site・tools-site のデプロイも止めるので、workspace を足したコミットには必ず `pnpm-lock.yaml` を含める。
- invalidation は月 1,000 パスまで無料。workflow では `/*` の 1 パスだけを指定する。`data/models.json` は invalidation せず、短めの TTL（例: 更新間隔と同じ）で回す。
- Lambda のコードを Terraform と workflow の両方が更新すると差分が出続ける。Terraform は初回のダミーコードだけを持ち、`lifecycle.ignore_changes` でコード更新を workflow に任せるなど、どちらが正本かを 1 つに決める。
- Lambda が取得に失敗したとき・件数が極端に少ないときは S3 を上書きしない（古いデータを出し続けるほうが空よりよい）。失敗は CloudWatch Logs に残すだけで、アラームは費用が出ない範囲に限る。
- 費用の前提（無料枠・料金プラン）が Step1 で覆った場合は、構成を変える前にユーザーに報告する。
- `terraform apply`・初回デプロイは公開と費用を伴う。実行前にユーザーへ確認する。

## ルール更新ポイント

- `site/openrouter-site/AGENTS.md`（変更）: デプロイ経路（workflow が正本、手元 `just` は緊急用）、費用の前提と、費用が増える変更（独自ドメイン・WAF・リクエスト時取得）をするときはユーザーに確認すること

## 進め方

- **実行主体**: メインのエージェント。Terraform の構文・プロバイダの現行仕様は `web-lookup`（`aws`・`ctx`）で確認しながら書く。
- **TODO化**: 「S3＋CloudFront」「refresher Lambda＋Scheduler」「OIDC＋Budgets」「workflow＋justfile」「初回 apply（ユーザー確認後）」の 5 TODO。
