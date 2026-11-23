---
type: Plan Step
status: planning-research
---

# Step1: AWS 最安構成と OpenRouter Models API の事前調査

## やること

- 静的サイト＋定期更新 JSON を AWS で最も安く公開する構成を確定し、月額の見積もりを出す。
- OpenRouter Models API の現行仕様（クエリパラメータ・ベンチマーク系フィールド・人気順の取り方・レート制限）を確認し、`core` の取得関数とスナップショットの形を決める。
- 結果は「要約＋参照 URL」としてこのファイルの「調査結果」に書き、Step2・Step5 の本文へ反映する。

## 調査観点

### AWS（`web-lookup` スキルの `aws` 系統 → 足りなければ `tav`）

- CloudFront の料金体系: 従量課金の無料枠（転送量・リクエスト数）と、定額の料金プラン（Free プランなど）の有無・条件。S3 オリジン＋OAC で Free プランが使えるか
- S3 のストレージ・リクエスト料金（数百 KB の JSON を 1 日数回 PUT、CloudFront 経由の GET）
- Lambda（Node 22 以降のランタイム、arm64）＋ EventBridge Scheduler の無料枠。Scheduler の料金と、EventBridge ルール（cron）との差
- 代替案との比較: (a) Lambda Function URL を CloudFront の背後に置きリクエスト時取得＋`s-maxage` キャッシュ、(b) GitHub Actions の cron で取得して S3 に上げる。リクエスト数・費用・障害時の挙動・運用負荷で比べ、第一候補（定期 Lambda）を覆す理由がないか
- Terraform state: S3 backend の `use_lockfile`（S3 ネイティブロック）が mise の Terraform 1.15 で使えるか。DynamoDB を使わずに済むか
- GitHub Actions からの認証: OIDC プロバイダと IAM ロールの Terraform 定義、`aws-actions/configure-aws-credentials` の現行メジャー
- AWS Budgets のアラート（月 1 USD など）が無料で作れる範囲
- リージョン: CloudFront は グローバル、S3・Lambda は `ap-northeast-1` でよいか（コスト差の有無）

### OpenRouter Models API（`skills/plugins/topics/skills/openrouter-docs` スキル → 足りなければ `tav`）

- `GET /api/v1/models` のクエリ: `model_authors`・`min_intelligence_index`・`min_coding_index`・`sort`（`most-popular` / `newest`）・`limit` の現行仕様と上限
- `benchmarks.artificial_analysis.intelligence_index` / `coding_index` のフィールド名が現存するか、他に比較に使える指標（速度・レイテンシ等）があるか
- 人気順の順位をスナップショットに残す方法（`sort=most-popular` で全件取れるか、2 回取得が必要か）
- 全件取得時のレスポンスサイズ（スナップショットの大きさ見積もり）
- ブラウザから直接叩けるか（CORS）— サイトでは叩かない方針だが、ローカル開発時のフォールバックに使えるかの確認
- レート制限（認証なしの上限）

## 調査結果

（未記入。調査後に要約＋参照 URL を書く）

## 読むべきファイル

- `tools/openrouter/model-list/model_list/fetch.py` / `pareto.py` — 現行のクエリとフィールドの使い方
- `tools/openrouter/model-select/model_select/fetch.py` / `scope.py` — `min_intelligence_index` と variant 除外
- `skills/plugins/topics/skills/openrouter-docs/references/models-pricing-benchmarks.md` — 既存の調査メモ

## 進め方

- **実行主体**: Web 調査はサブエージェント（`general-purpose`）に AWS と OpenRouter の 2 本で並行委任し、要約と URL だけを返させる。構成の採否はメインが決める。
- **TODO化**: AWS・OpenRouter の 2 項目。結果を Step2・Step5 の「決定事項」へ反映するところまでを 1 TODO に含める。
