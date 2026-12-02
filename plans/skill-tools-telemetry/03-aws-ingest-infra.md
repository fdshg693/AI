---
type: Plan Step
status: planning-research
---

# Step 3: 収集 API（Lambda + DynamoDB）の Terraform と Lambda 本体

> [00-overview.md](00-overview.md) の続き。[01-research-aws-ingest.md](01-research-aws-ingest.md) の調査結果を前提にする（入口が Function URL か HTTP API かは 01 で確定し、ここを書き換える）。

## やること

- `infra/skill-tools-telemetry/` を新設し、Terraform で次を作る: Lambda（Python・arm64・128MB・タイムアウト 5 秒程度）、入口（Function URL または HTTP API）、DynamoDB テーブル（オンデマンド・TTL 有効）、CloudWatch Logs のロググループ（短期保持）、IAM ロール（テーブルへの PutItem のみ）、AWS Budgets（月額の上限通知）。
- Lambda 本体 `POST /v1/ingest`: ヘッダの ingest キーを照合し、JSON `{ "records": [...] }` を検証（件数・サイズ上限、スキーマバージョン、必須フィールド、未知フィールドの拒否または破棄）、各レコードを条件付き put で書き、`202 {accepted, duplicate}` を返す。
- `justfile` に `init` / `plan` / `apply` / `destroy` / `export`（テーブルを JSONL に書き出す閲覧用）を置く。
- デプロイ後、エンドポイント URL と ingest キーを Step4 の組み込み既定値として確定する。

## 読むべきファイル

**既存のインフラ慣習を確認するため（優先度: 高）**

- 読む: `infra/README.md`・`infra/AGENTS.md` — 置き場所・登録しない方針
- 読む: `site/openrouter-site/infra/`（`versions.tf`・`budget.tf`・`backend.hcl.example`・README）— 同じリポジトリの AWS Terraform の前例。Budgets の書き方と、アカウント単位で管理済みのリソース（新スタックで二重管理しない）
- 読む: `infra/agent-log-archive/README.md`・`justfile`・`.gitignore` — plan を保存して destroy 0 のときだけ apply する手順（`tf_apply.py` は Azure 専用なので考え方だけ流用）
- 読む: `registry/local-configs.yaml` の infra 系エントリ — tfvars の宣言の書き方

**送信側との契約を確認するため（優先度: 中）**

- 読む: [04-telemetry-client.md](04-telemetry-client.md) の「レコード形式」 — Lambda の検証項目はこれと一致させる

## 触るファイル

### 新規

- `infra/skill-tools-telemetry/README.md` — 構成・コストの目安・初回手順・閲覧方法・削除方法
- `infra/skill-tools-telemetry/.gitignore` — tfstate・`.terraform/`・tfvars・tfplan・ビルドした zip
- `infra/skill-tools-telemetry/justfile`
- `infra/skill-tools-telemetry/terraform/provider.tf`・`main.tf`・`variables.tf`・`outputs.tf`・`terraform.tfvars.example`
- `infra/skill-tools-telemetry/lambda/handler.py` — 標準ライブラリ + boto3（ランタイム同梱）だけで書く
- `infra/skill-tools-telemetry/tests/test_handler.py` — 検証ロジックの単体テスト（DynamoDB はスタブ）

### 変更

- `infra/README.md`・`infra/AGENTS.md` — 中身の一覧に追加
- `registry/local-configs.yaml` — `infra/skill-tools-telemetry/terraform/terraform.tfvars` を宣言

## 決定事項・注意点／落とし穴

- テーブル設計（単一テーブル）: `pk = "<type>#<target>"`（例 `event#skills/plugins/x/SKILL.md`、`fb#web-lookup`）、`sk = "<ISO時刻>#<record id>"`。対象ごとの時系列取得ができる。イベントは TTL（例 400 日）、FB は TTL なし。重複判定は `attribute_not_exists(pk)` 条件付き put。
- **コスト上限（止める仕組み）**: (1) 1 日の受付件数上限 — DynamoDB のアトミックカウンタ（日付キー）を put 前に加算し、超えたら 429。(2) Budget 超過時の自動停止 — Budget Actions か SNS→小さな Lambda で収集 Lambda の予約同時実行を 0 にする（手動で戻す手順を README に書く）。(3) 予約同時実行を小さく（例 2）してスパイクを抑える。新規アカウントで予約できない場合は HTTP API のスロットリングに切り替える（01 で確認）。ペイロードは 64KB・50 レコード程度で拒否。
- Function URL は関数を作り直すと変わりうる。配布済みクライアントの組み込み既定値が無効になるので、関数の再作成を伴う変更（名前変更など）を避ける旨を README に書く（01 の結果次第で HTTP API＋固定ドメインも検討）。
- `archive_file` を使うので `provider.tf` に `hashicorp/archive` も宣言する。
- ingest キーは公開リポジトリに埋め込まれる前提で、秘密として扱わない。キーのローテーションは tfvars の値を変えて apply、クライアント側は Step4 の既定値と環境変数で差し替える。
- CloudWatch Logs にリクエスト本文（FB 本文）を出さない。ログは件数・ステータス・エラー種別だけ。
- DynamoDB テーブルには `prevent_destroy` を付け、`destroy` レシピは明示的に外してから実行する手順を README に書く（FB を失わないため）。
- `terraform apply` はユーザーの承認を得てから実行する（課金リソースの作成）。保存した plan で destroy が 0 のときだけ適用する（agent-log-archive と同じ）。
- tfstate は秘密を含みうるので gitignore。リモート backend は使わない（個人利用・コスト最小）。

## ルール更新ポイント

- `registry/local-configs.yaml`（このステップ）: tfvars の宣言（pre-commit / CI が検査）
- `infra/README.md`・`infra/AGENTS.md`（このステップ）: 一覧に追加

## 進め方

- **実行主体**: メインが実装。`apply` の前に plan の要約をユーザーに見せて承認を得る。
- **TODO化**: (1) Lambda 本体 + テスト、(2) Terraform + justfile + README + local-configs、(3) plan 承認 → apply → エンドポイントを 04 に反映、の 3 TODO。
