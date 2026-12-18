---
type: Plan Step
status: implementing-done
---

# Step 1: AWS 収集 API の構成とコストの事前調査

> [00-overview.md](00-overview.md) の続き。

## やること

収集 API を最小コストで作るための AWS の料金・制限を確認し、構成を確定する。アカウント共通の AWS 規約（`temp/aws-conventions/README.md`。[概要の「AWS の共通規約」](00-overview.md#aws-の共通規約)）で決まっていること（タグ・state の置き場所）は調査の対象にしない。このステップではコードは書かない。確定した前提は [03-aws-ingest-infra.md](03-aws-ingest-infra.md) と [04-telemetry-client.md](04-telemetry-client.md) の本文へ直接反映する。

## 調査観点

- **入口の選択**: Lambda Function URL（追加料金なし・スロットリング機能なし）と API Gateway HTTP API（リクエスト課金・ステージ単位のスロットリングあり）の料金と制限。Function URL で十分か、悪用時のコスト上限のために HTTP API が要るか
- **Lambda の同時実行上限**: 予約同時実行（reserved concurrency）でコスト上限をかけられるか。新規アカウントのアカウント同時実行上限（10 の場合がある）と「未予約を 10 残す」制約で予約が設定できないケースの有無と回避策
- **Lambda の料金**: arm64・128MB・Python ランタイムの無料枠と超過単価、CloudWatch Logs の取り込み単価と保持期間設定（7 日など）
- **DynamoDB**: オンデマンドの書き込み・ストレージ単価、TTL（削除は無料か）、条件付き put（`attribute_not_exists`）での冪等化、無料枠の対象（プロビジョンドのみか）。プロビジョンド 1 WCU との比較
- **代替**: S3 に 1 リクエスト 1 オブジェクトで置く案（PUT 単価・後から Athena で読むコスト）との比較
- **コスト監視と自動停止**: AWS Budgets の無料枠（予算数）とメール通知、予算を `RepoPath` タグ（`TagKeyValue`）で絞る書き方とタグ付き費用の反映の遅れ、Budget Actions または SNS→Lambda で対象 Lambda の予約同時実行を 0 にして止める方法と、その Terraform 定義。1 日の書き込み件数上限を DynamoDB のアトミックカウンタで持つ場合の追加コスト
- **独自ドメインの要否**: 組み込みの既定 URL を変えずに済むよう、`ai-infra-skill-tools-telemetry.seiwan.com` を使うか。HTTP API のカスタムドメイン + ACM（リージョン）の追加費用と、Function URL で独自ドメインを使う場合に CloudFront が要るか。使うなら `temp/aws-conventions/domain.md` に従う（ゾーンは管理外の共有資源）
- **既存スタックとの共存**: アカウント単位のリソース（Budgets の無料枠、Lambda の同時実行数など）を、同じ AWS アカウントの `site/openrouter-site/infra/` や aws-study と取り合わないか。コスト配分タグはこのスタックで管理しない（規約で確定済み）
- **Terraform**: `hashicorp/aws` provider の現行メジャー、`aws_lambda_function_url`・`archive_file`（`hashicorp/archive` provider）でのデプロイパッケージ作成の定石。Function URL は関数を作り直すと変わるか（配布済みクライアントの既定値が無効になる条件）
- **認証情報**: 手元の AWS 認証（`aws configure` / SSO プロファイル）の有無。無ければ 03 の前提（プロファイル名を tfvars で渡す）を決める

調査は `web-lookup` スキルの `aws` 系統（AWS 公式ドキュメント・料金ページ）を優先し、足りない部分だけ `tav`（一般 Web）を使う。

## 調査結果

2026-12-19 に確認。単価の表・費用の計算・不採用案の理由は [progress/01-research-results.md](progress/01-research-results.md)。

**確定した構成**: Lambda Function URL（`NONE` 認証）+ Lambda（Python 3.14・arm64・128 MB・予約同時実行 2）+ DynamoDB オンデマンド。API Gateway・独自ドメインは使わない。

- **入口**: Function URL は追加料金が無い。予約同時実行の 10 倍が最大 RPS になり、超過分は 429（[Function URL の設定](https://docs.aws.amazon.com/lambda/latest/dg/urls-configuration.html)）。HTTP API は 1.29 USD/100 万件が上乗せされ、スロットリングは[ベストエフォート](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-throttling.html)。
- **同時実行**: このアカウントの上限は 1,001（未予約 985）なので予約できる。未予約は 100 を残す必要がある。予約 0 で関数は止まる（[予約同時実行](https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html)）。
- **費用**: 通常利用は月 0.01 USD 程度。上限まで叩かれ続けた場合は約 19 USD/月（[Lambda の料金](https://aws.amazon.com/lambda/pricing/)）。
- **ログ**: 既定では呼び出しごとにシステムログが出る。JSON 形式 + システムログ `WARN` なら成功時の `start`・`report` は出ない（[ログレベル](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs-log-level.html)）。
- **DynamoDB**: 書き込みは 1 KB 単位で 0.715 USD/100 万。[条件付き put は失敗しても書き込み単位を消費する](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/WorkingWithItems.html)。[TTL の削除は無料](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html)で、期限から数日以内に消える。
- **自動停止**: [Budget Actions](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-controls.html) は IAM・SCP・EC2・RDS だけが対象なので、SNS → 停止用 Lambda にする。[Budget の更新は 1 日最大 3 回](https://docs.aws.amazon.com/cost-management/latest/userguide/bcm-lite-use-budget.html)。[実績の通知は予算期間に 1 回だけ](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-best-practices.html)。
- **独自ドメイン**: 使わない。Function URL に付けるには [CloudFront](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistS3AndCustomOrigins.html) が要る。
- **既存スタックとの共存**: 通知だけの予算は無料で、既存 4 個と取り合わない。Lambda・DynamoDB・ログの無料枠はアカウントで共有なので、費用の見積もりでは当てにしない。
- **Terraform**: `hashicorp/aws` は 6.75.0、`hashicorp/archive` は 2.8.1 が最新。[`aws_lambda_function_url`](https://registry.terraform.io/providers/hashicorp/aws/latest/docs/resources/lambda_function_url) は `NONE` のとき公開に要る 2 つの権限を自動で付ける。URL を作り直すと別の URL になる。
- **認証情報**: 手元の `default` プロファイルで認証できる（IAM ユーザー、リージョン ap-northeast-1）。
- **未確認**: Lambda が 429 で拒否した分が課金されないことを明記した公式の文は見つからなかった（料金ページの「requests served」からの解釈）。

## 進め方

- **実行主体**: Web 調査はサブエージェントに委任してよい（取得ページの全文をメインのコンテキストに持ち込まないため）。構成の採否はメインが決める。
- **TODO化**: 調査観点の各箇条を 1 項目にし、最後に「03・04 への反映」を 1 項目置く。
