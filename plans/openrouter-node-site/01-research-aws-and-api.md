---
type: Plan Step
status: implementing-done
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

2026-11-23 に調査した。詳細と参照 URL → [progress/01-research-results.md](progress/01-research-results.md)。Step2〜6 のプラン本文には反映済み。

### 構成の採否

- **AWS は第一候補の構成のままにする**: private S3＋CloudFront（OAC・従量課金の常時無料枠）＋定期更新 Lambda（`nodejs24.x`・arm64）＋EventBridge Scheduler。見積もりは月 $0.00〜0.01。
  - CloudFront の定額 Free プランは使わない。WAF の関連付けが必須で、アカウントの条件もあるため。大量アクセスで請求が心配になったときの逃げ道として残す。
  - 代替案（リクエスト時に取得する Function URL、GitHub Actions の cron）を採る理由は無かった。
- **Terraform**: S3 backend＋`use_lockfile` にし、DynamoDB は使わない。mise の Terraform は 1.17.0。state バケットは `infra/bootstrap/`（local state）で作り、バージョニングを有効にする。
- **GitHub OIDC**: `aws-actions/configure-aws-credentials@v6` を使い、信頼ポリシーは `sub=repo:OWNER/REPO:ref:refs/heads/main` で縛る。`thumbprint_list` は不要。
- **Budgets**: 無料で作れる。$1/月で、ACTUAL と FORECASTED の 2 通知を付ける。従量課金には請求の上限が無いので必須にする。

### OpenRouter Models API

- `GET /api/v1/models?sort=most-popular&limit=1000` の 1 回で、全件（477 件）が人気順に返る。順位は配列の位置＋1。
  - `limit` の上限は 1000 で、超えると 400 になる。
  - 既定で出力モダリティが絞られている（`output_modalities=all` だと 743 件）。
- **`coding_index`・`agentic_index` は全モデルで値が null**（キーは残っている）。値があるのは `intelligence_index` で、106 件（variant を除くと 65 件）。
  - `engineering_index` も 106 件にあるが、intelligence との相関が 0.996 なので採らない。
- **Terminal-Bench は OpenRouter に単独の値が無い**: Intelligence Index v5.0.1 の構成要素の 1 つ（重み 10%）。
- **`~` 始まりの ID**: 19 件ある「最新版を指すエイリアス」で、実体のモデルと重複する。`:` 付きの variant と同じく除外する。
- **ルーター系の 8 件**: prompt・completion の価格が `"-1"` になっている。
- `overrides[]` は今も残っているので、「ベース値と overrides の最大値」を取る価格の方式は使える。
- **スナップショットの大きさ**: 正規化した全件で約 122 KB（gzip で約 14 KB）。
- CORS は許可されている。`/models` 固有のレート制限は無い。

### 指標の決定（ユーザー確認済み・2026-11-23）

- 比較の指標は `intelligence_index` の 1 本にする。CLI の `--metric` とサイトの指標切り替えは作らない。
- intelligence の構成要素（Terminal-Bench など）への分解は任意機能にする。
  - データ源は Artificial Analysis の無料 Data API（`GET https://artificialanalysis.ai/api/v2/data/llms/models`、`x-api-key` で認証）の `evaluations`。AA のキーがあるときだけ動かす。
  - 必要なもの: 帰属表示、OpenRouter の ID と AA の ID の照合。
  - v5 の評価キー名とレート制限は、キーを取得してから実データで確かめる。

## 読むべきファイル

- `tools/openrouter/model-list/model_list/fetch.py` / `pareto.py` — 現行のクエリとフィールドの使い方
- `tools/openrouter/model-select/model_select/fetch.py` / `scope.py` — `min_intelligence_index` と variant 除外
- `skills/plugins/topics/skills/openrouter-docs/references/models-pricing-benchmarks.md` — 既存の調査メモ

## 進め方

- **実行主体**: Web 調査はサブエージェント（`general-purpose`）に AWS と OpenRouter の 2 本で並行委任し、要約と URL だけを返させる。構成の採否はメインが決める。
- **TODO化**: AWS・OpenRouter の 2 項目。結果を Step2・Step5 の「決定事項」へ反映するところまでを 1 TODO に含める。
