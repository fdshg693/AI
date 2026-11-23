---
type: Plan Step
status: done
---

# Step5: AWS の Terraform とデプロイ workflow

## やること

- `site/openrouter-site/infra/` に Terraform で次を定義する（構成は Step1 で確定した。費用の見積もりは月 $0.00〜0.01）。
  - S3 バケット（非公開）。prefix `site/`（静的ファイル）と `data/`（スナップショット）を分ける
  - CloudFront ディストリビューション（OAC で S3 を参照、`*.cloudfront.net` で公開）。従量課金の常時無料枠で使い、定額プラン（`aws_pricingplanmanager_subscription`）と WAF は付けない。`forwarded_values` ではなくキャッシュポリシーを使い、`data/` と静的ファイルでポリシーを分ける
  - 定期更新 Lambda（`nodejs24.x`・arm64・128〜256 MB）と EventBridge Scheduler（`rate(6 hours)`、リトライ付き）
    - `core` で取得・正規化し、`data/models.json` を `Cache-Control: public, max-age=300` 付きで S3 に書く。取得に失敗したときは上書きしない
    - EventBridge のスケジュールルール（cron）は legacy 扱いなので使わない
  - Lambda の IAM ロール（`data/` prefix への PutObject だけ）。ロググループは Terraform で明示的に作り、`retention_in_days = 14`
  - AWS Budgets（`aws_budgets_budget`、$1/月、ACTUAL と FORECASTED の 2 通知。無料）
  - GitHub Actions 用の OIDC プロバイダと IAM ロール（静的ファイルの同期・invalidation・Lambda コード更新だけ）。`thumbprint_list` は付けない（任意で、使われない）
- `site/openrouter-site/refresher/` に Lambda のハンドラを書き、`core` ごと 1 ファイルにバンドルする。
- アンブレラに `.github/workflows/openrouter-site.yml` を作り、`main` への push（対象パスの変更時）でビルド→S3 同期→CloudFront invalidation→Lambda コード更新を行う。
- 初回は手元から次の順で準備し（ユーザー確認のうえ）、公開 URL を README に書く。
  1. state 用 S3 バケットを `infra/bootstrap/`（local state）の小さな Terraform で 1 回だけ apply して作る。バージョニング・SSE-S3・パブリックアクセスブロックを有効にする
  2. GitHub の OIDC プロバイダがアカウントに既にあるかを `aws iam list-open-id-connect-providers` で確認する。あれば `data` source で参照し、無ければ作る（重複作成はエラーになる）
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
- `site/openrouter-site/infra/bootstrap/`（新規）— state バケット（local state）
- `pnpm-workspace.yaml`（変更）— `site/openrouter-site/refresher` を追加
- `pnpm-lock.yaml`（変更）— `pnpm install` で更新
- `.github/workflows/openrouter-site.yml`（新規）
- `registry/local-configs.yaml`（変更）— `site/openrouter-site/infra/terraform.tfvars` を宣言
- アンブレラの `justfile`（変更）— `openrouter-site-plan` / `openrouter-site-deploy`（手元からの同期）

## 決定事項・注意点／落とし穴

- backend は S3＋`use_lockfile = true`（S3 ネイティブロック。Terraform 1.11 で GA、mise の 1.17.0 で使える）。DynamoDB のロックは deprecated なので使わない。
- workflow の認証は `aws-actions/configure-aws-credentials@v6`。信頼ポリシーは `aud=sts.amazonaws.com` と `sub=repo:OWNER/REPO:ref:refs/heads/main` を StringEquals で縛る。
- AWS のアカウント ID・ロール ARN などは `terraform.tfvars`（gitignore）と GitHub の Variables に置き、リポジトリに書かない。公開リポジトリなので secretlint の対象も確認する。
- OIDC ロールの信頼ポリシーは、このリポジトリの `main` ブランチ（と必要なら environment）に限定する。
- workflow の発火: アンブレラから見るとサブモジュールの中のパスは `paths` で拾えないので、`tools-site.yml` と同じく `site`・`tools` のポインタの変更と `workflow_dispatch` で発火させる。ジョブの最初で、前後のポインタ間に `site/openrouter-site/`・`tools/openrouter/`・`pnpm-lock.yaml` の差分があるかを `git diff` で調べ、無ければ以降を飛ばす（他のサイトやツールの変更のたびにデプロイしない）。
- S3 への静的ファイルの同期は `site/` prefix だけを対象にする。`--delete` を付けるときも、`data/` が消えないことをコマンドの対象範囲で保証する。
- workflow は `pnpm install --frozen-lockfile` で入れる。ロックの更新漏れは skills-site・tools-site のデプロイも止めるので、workspace を足したコミットには必ず `pnpm-lock.yaml` を含める。
- invalidation は月 1,000 パスまで無料。workflow では `/*` の 1 パスだけを指定する。`data/models.json` は invalidation せず、`max-age=300` で回す（リクエストが増えても無料枠に収まる）。
- Lambda のコードを Terraform と workflow の両方が更新すると差分が出続ける。Terraform は初回のダミーコードだけを持ち、`lifecycle.ignore_changes` でコード更新を workflow に任せるなど、どちらが正本かを 1 つに決める。
- Lambda が取得に失敗したとき・件数が極端に少ないときは S3 を上書きしない（古いデータを出し続けるほうが空よりよい）。失敗は CloudWatch Logs に残すだけで、アラームは費用が出ない範囲に限る。
- 従量課金には請求の上限が無い。大量アクセスで請求が心配になったら、定額 Free プラン（WAF 必須、aws provider 6.69.0 以上、Free Tier 利用中のアカウントは対象外）への切り替えをユーザーに提案する。勝手に切り替えない。
- `terraform apply`・初回デプロイは公開と費用を伴う。実行前にユーザーへ確認する。

## ルール更新ポイント

- `site/openrouter-site/AGENTS.md`（変更）: デプロイ経路（workflow が正本、手元 `just` は緊急用）、費用の前提と、費用が増える変更（独自ドメイン・WAF・リクエスト時取得）をするときはユーザーに確認すること

## 進め方

- **実行主体**: メインのエージェント。Terraform の構文・プロバイダの現行仕様は `web-lookup`（`aws`・`ctx`）で確認しながら書く。
- **TODO化**: 「S3＋CloudFront」「refresher Lambda＋Scheduler」「OIDC＋Budgets」「workflow＋justfile」「初回 apply（ユーザー確認後）」の 5 TODO。

## 実行中に判明した変更

- Step1 の結果を反映した: ランタイム、Scheduler、キャッシュの TTL、state の作り方（bootstrap・`use_lockfile`）、OIDC、Budgets を確定した。AA キーを SSM に置く手順を足した。
- Step2 の結果を反映した（2026-11-23）: AA API を使わなくなったので、SSM の AA キー・`ssm:GetParameter`・その準備手順を外した。詳細 → [progress/02-core-results.md](progress/02-core-results.md)
- Step5 の実装で決めた細部（2026-11-23）:
  - 配信: 1 つのバケットを CloudFront の 2 オリジンで参照する。既定のビヘイビアは origin_path `/site`、`/data/*` は prefix なしのオリジン。CloudFront Functions でのパス書き換えは使わない。
  - キャッシュ: 静的ファイルは Managed-CachingOptimized でオリジンの Cache-Control に従う。`index.html` は `no-cache`、`assets/` は `max-age=31536000, immutable`。`data/` は独自ポリシー（min 0・default 300・max 3600）。レスポンスヘッダは Managed-SecurityHeadersPolicy。
  - デプロイ処理は `site/openrouter-site/scripts/deploy.sh` にまとめ、workflow と `just openrouter-site-deploy` が共有する。ほかに `just openrouter-site-plan` / `-refresh`（Lambda を 1 回実行）/ `-set-github-vars` / `-url` を足した（bash を使うものは `[unix]`）。
  - workflow が読む GitHub Variables は `OPENROUTER_SITE_AWS_ROLE_ARN`・`_AWS_REGION`・`_BUCKET`・`_DISTRIBUTION_ID`・`_FUNCTION_NAME`。揃っていなければデプロイだけ飛ばす。PR ではビルドとテストだけを行う。
  - backend の bucket 名にアカウント ID が入るので、`backend "s3" {}` の部分設定にして `infra/backend.hcl`（gitignore、`backend.hcl.example` をコミット）で渡す。`registry/local-configs.yaml` に `terraform.tfvars` と `backend.hcl` を宣言した。
  - refresher は取得と書き込み判定（`src/refresh.ts`、テストあり）と S3 への書き込み（`src/handler.ts`）に分けた。`@aws-sdk/client-s3` はランタイム同梱のものを使い、バンドルから外す（7.5 KB）。非同期呼び出しの再試行は Lambda 側 1 回、Scheduler 側 2 回。
  - GitHub の OIDC プロバイダはアカウントに既にあったので `create_github_oidc_provider = false`（data source で参照）。
  - aws provider は 6.73.0、archive は 2.8.1。`.terraform.lock.hcl` は darwin_arm64・linux_amd64・windows_amd64 の 3 つで作った。
  - 確認: bootstrap（6 リソース）→ 本体 apply（19 リソース）→ deploy → refresh（477 件）。CloudFront 越しに `/`・`/data/models.json`・`assets/` のヘッダと、存在しないパスが 403 になることを curl で、描画とコンソールエラーなしを Playwright で確かめた。GitHub Variables も設定済み。workflow 自体は main への push 後に初めて動く。
