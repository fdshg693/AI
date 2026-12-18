---
type: Plan Step
status: ready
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

（未着手。要約 + 参照 URL をここに書き、確定した構成を 03 の「決定事項」へ反映する）

## 進め方

- **実行主体**: Web 調査はサブエージェントに委任してよい（取得ページの全文をメインのコンテキストに持ち込まないため）。構成の採否はメインが決める。
- **TODO化**: 調査観点の各箇条を 1 項目にし、最後に「03・04 への反映」を 1 項目置く。
