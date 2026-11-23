# Step1 調査結果の詳細

[01-research-aws-and-api.md](../01-research-aws-and-api.md) の「調査結果」の根拠。後続ステップの正本はプラン本文で、ここは参照用。

- 調査日: 2026-11-23
- OpenRouter は認証なしの curl で実データを確かめた（約 20 回）。
- AWS・AA は web-lookup の `aws`・`grep`・`page` で調べた（`tav`・`ctx` は API キー未設定で使えなかった）。WebSearch／WebFetch は使っていない。
- 「要確認」は記憶値か、文書から読み取っただけのもの。

## OpenRouter Models API（`B=https://openrouter.ai/api/v1/models`）

- **件数と出力モダリティ**:
  - パラメータなしで 477 件が返る（`total_count:477`、`links.next:null`）。
  - 既定で出力モダリティが絞られている。`output_modalities=all` を付けると 743 件（増えるのは image・speech・embeddings・video・rerank など）。
- **`limit`**: 上限は 1000。超えると 400（`Too big: expected number to be <=1000`）。省略すると全件が返る。
- **`offset`**: 効く。`links.next` に次ページの URL が入る。
- **`model_authors`・`min_intelligence_index`**: どちらも効く。
- **`min_coding_index`**: 0 件になる（値が全件 null のため）。
- **`sort`**:
  - 公式リファレンスが挙げる値: `most-popular`・`newest`・`top-weekly`・価格順・`context-high-to-low`・`throughput-high-to-low`・`latency-low-to-high`・各 index の `*-high-to-low`・`design-arena-elo-high-to-low`。
  - 不正な値を渡すと `data` が null になる。
- **人気順**: `sort=most-popular&limit=1000` の 1 回で全 477 件が取れ、抜けはない。順位は配列の位置＋1 にすればよく、2 回目の取得は要らない。
- **ベンチマーク**（`benchmarks.artificial_analysis`）:
  - `intelligence_index` に値があるのは 106 件（variant を除くと 65 件）。
  - `coding_index`・`agentic_index` はキーだけ残り、値は全件 null。
  - 新しいキー: `engineering_index`（106 件、公式の `sort` にもある）、`finance_and_accounting_index`・`legal_index` などの業務領域別の指数、`openness_index`、`multilingual_index`。
    - `engineering_index` と `intelligence_index` の相関は 0.996 で、2 本目の指標として持つ意味がない。
  - `design_arena`（`arena`×`category` ごとの ELO）は 187 件。
  - throughput・latency はレスポンスのフィールドに無く、並び順として使えるだけ。
- **Terminal-Bench**: OpenRouter のレスポンスには単独の値が無い。Intelligence Index v5.0.1 の 9 評価の 1 つ（Coding カテゴリ、重み 10%）。
- **価格**:
  - 値は文字列の $/token。
  - `overrides[]`（形は `{min_prompt_tokens, prompt, completion, input_cache_read, input_cache_write}`）は 87 件にある。「ベース値と overrides の最大値」を取る方式はそのまま使える。
  - ルーター系の 8 件は prompt・completion が **`"-1"`**（`openrouter/auto`・`openrouter/fusion`・`nvidia/switchyard` など）。
- **variant と `~` エイリアス**:
  - `:` を含む ID は 104 件（`:batch` が 92、`:free` が 12）。`:thinking` は今は無い。
  - `~` 始まりの ID は 19 件。どれも `alias_target {name, slug}` を持つ「最新版を指すエイリアス」で、実体のモデルと重複する。
- **その他の新しいフィールド**: `hugging_face_id`・`knowledge_cutoff`・`alias_target`・`endpoints`（API パスの配列で、プロバイダ情報ではない）。
- **サイズ**:
  - 全件の生 JSON は 927 KB（gzip で 86 KB）。
  - 必要な項目だけに正規化すると、477 件で約 122 KB（gzip で約 14 KB）。
- **CORS**: GET に `access-control-allow-origin: *` が付き、ブラウザから直接呼べる（このサイトでは使わない）。
  - 応答には `cache-control: public, max-age=120, stale-while-revalidate=3600` が付いている。
- **レート制限**: `/models` 固有の上限は文書に無く、`X-RateLimit-*` ヘッダも無い。6 時間ごとに 1 回なら問題ない。
- **参照**:
  - https://openrouter.ai/docs/api/api-reference/models/list-all-models-and-their-properties
  - https://openrouter.ai/docs/api_reference/limits

## Artificial Analysis Data API（intelligence の分解用）

- **API**: 無料 API は `GET https://artificialanalysis.ai/api/v2/data/llms/models` で、`x-api-key` ヘッダで認証する。
  - モデルごとの `evaluations` に、各評価のスコアと各 index が入る。公開コードで確認できたキーの例は `artificial_analysis_intelligence_index`・`terminalbench_hard`・`scicode`・`hle`・`lcr`・`tau2`。
  - 参照: https://artificialanalysis.ai/api-reference ・ https://github.com/alexfazio/artificial-analysis-compare
- **帰属表示**: 無料 API は、利用のたびに帰属表示が必須。サイトに「Data: Artificial Analysis」のような表記とリンクを出す。
- **ID の照合**: AA は ID を安定した識別子として使うことを推奨している。OpenRouter の ID と AA の slug は体系が違うので、照合ロジックか対応表が要る。
- **未確認（キー取得後に実データで確かめる）**:
  - Intelligence Index v5.0.1 の 9 評価（AA-Briefcase・AutomationBench-AA・GDP.pdf・FrontierCode-AA 2.0・Terminal-Bench 4.0・AA-Omniscience・HLE-Diamond・CritPt・Terminal-Bench-Science）の現行のキー名
  - 無料 API のレート制限
  - 参照: https://artificialanalysis.ai/methodology/intelligence-benchmarking

## AWS

- **CloudFront**:
  - 常時無料枠はアカウント全体で月 1 TB の転送と 1,000 万リクエスト。新 Free Tier の Free・Paid どちらのプランでも対象になる。invalidation は月 1,000 パスまで無料で、`/*` は 1 パスと数える。
  - 定額プラン（Free $0／Pro $15 など、2025-11 開始）の条件:
    - WAF Web ACL の関連付けが必須で、ACL は us-east-1 に作る。
    - OAC が必須。
    - Free Tier を利用中のアカウントは対象外と読める（要確認）。
    - Terraform は aws provider 6.69.0 以上の `aws_pricingplanmanager_subscription` で扱える。
    - この規模では従量課金の無料枠で足りるので使わない。大量アクセスで請求が心配になったときの逃げ道として残す。
  - 参照:
    - https://aws.amazon.com/cloudfront/faqs/
    - https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/flat-rate-pricing-plan.html
    - https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/PayingForInvalidation.html
- **S3**:
  - 常時無料枠は無い。2025-07-15 以降の新規アカウントは 12 か月無料枠の代わりにクレジット制。
  - 東京の単価は Standard 約 $0.025/GB、PUT 約 $0.0047/1,000 件（要確認）。この使い方なら月 $0.001 程度。
  - 参照: https://aws.amazon.com/s3/pricing/
- **Lambda**:
  - 常時無料枠は月 100 万リクエストと 400,000 GB 秒。
  - ランタイムは **`nodejs24.x`＋arm64**。`nodejs26.x` は 2026-11 に出たばかりで、provider の対応が未確認なので使わない。
  - 参照: https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html
- **EventBridge Scheduler**:
  - 月 1,400 万回まで無料。リトライ、DLQ、タイムゾーン指定が使える。
  - スケジュールルール（cron）は AWS 自身が legacy 扱いにしているので、Scheduler を使う。
  - 参照: https://aws.amazon.com/eventbridge/pricing/
- **代替案**: 定期実行の Lambda を覆す理由は無い。
  - (a) リクエスト時に取得する Function URL 方式: キャッシュが切れた状態で上流が落ちていると失敗する。stale-if-error の設計も要る。
  - (b) GitHub Actions の cron: 実行の遅延やスキップがある。公開リポジトリでは 60 日間動きが無いと schedule が止まる（要確認）。
- **Terraform state**:
  - `use_lockfile`（S3 ネイティブロック）は 1.10 で導入、1.11 で GA。同時に DynamoDB ロックは deprecated になった。
  - mise の Terraform は **1.17.0**（プラン作成時の想定 1.15 ではない）で、問題なく使える。
  - state バケットはバージョニング、SSE-S3、パブリックアクセスブロックを有効にし、`infra/bootstrap/`（local state）で作る。
  - 参照: https://developer.hashicorp.com/terraform/language/backend/s3
- **GitHub OIDC**:
  - `aws_iam_openid_connect_provider` の `thumbprint_list` は任意。
  - 信頼ポリシーは `aud=sts.amazonaws.com` と `sub=repo:OWNER/REPO:ref:refs/heads/main` を StringEquals で縛る。sub を制限しない信頼ポリシーは IAM が拒否する。
  - `aws-actions/configure-aws-credentials` の現行メジャーは **v6**。
  - プロバイダの有無は `aws iam list-open-id-connect-providers` で確かめる。あれば `data "aws_iam_openid_connect_provider"` で参照する。
  - 参照: https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_create_for-idp_oidc.html
- **Budgets**: 予算の監視とメール通知は無料（有料なのはアクション付きの予算で、それも 2 つまで無料）。`aws_budgets_budget` で $1/月、ACTUAL と FORECASTED の 2 通知を設定する。
  - 参照: https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/
- **リージョン**: この規模では東京と us-east-1 の差は誤差。独自ドメインが無いので ACM も要らない。S3 と Lambda は `ap-northeast-1` に置く。
- **CloudWatch Logs**: 無料枠は 5 GB。ロググループを Terraform で明示的に作り、`retention_in_days = 14` にする。

## 月額見積もり

| 項目                        | 想定使用量                       | 費用               |
| --------------------------- | -------------------------------- | ------------------ |
| CloudFront                  | 数百リクエスト、1 GB 未満        | $0（常時無料枠）   |
| S3（サイト・データ・state） | 数 MB、PUT 約 150 回、GET 数百回 | 約 $0.001          |
| Lambda＋Scheduler           | 月 120 回 × 数秒                 | $0                 |
| CloudWatch Logs・Budgets    | 1 MB 未満、予算 1 つ             | $0                 |
| **合計**                    |                                  | **約 $0.00〜0.01** |

## 計画を変えうるリスク

- 従量課金には請求の上限が無い。DDoS などに備えて Budgets の通知は必須にする。請求が本当に心配になったら、定額 Free プラン（WAF 必須）に切り替える。
- 新 Free Tier のアカウントは、6 か月後に Paid へ移らないと閉鎖される。常時無料枠は Paid に移っても続く。
- AA API のキー名が変わったり ID の照合が崩れたりした場合は、分解の欄だけ欠ける。本体（OpenRouter のデータ）は止めない。
