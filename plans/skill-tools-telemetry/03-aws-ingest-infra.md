---
type: Plan Step
status: planning-research
---

# Step 3: 収集 API（Lambda + DynamoDB）の Terraform と Lambda 本体

> [00-overview.md](00-overview.md) の続き。[01-research-aws-ingest.md](01-research-aws-ingest.md) の調査結果を前提にする（入口が Function URL か HTTP API か、独自ドメインを使うかは 01 で確定し、ここを書き換える）。AWS の書き方はアカウント共通の規約 `temp/aws-conventions/` に従う（[概要の「AWS の共通規約」](00-overview.md#aws-の共通規約)）。

## やること

- `infra/skill-tools-telemetry/` を新設し、Terraform で次を作る: Lambda（Python・arm64・128MB・タイムアウト 5 秒程度）、入口（Function URL または HTTP API）、DynamoDB テーブル（オンデマンド・TTL 有効）、CloudWatch Logs のロググループ（短期保持）、IAM ロール（テーブルへの PutItem のみ）、AWS Budgets（`RepoPath` タグで絞った月額の上限通知と自動停止）。
- タグと state を規約どおりに設定する: provider の `default_tags` に `Repo`・`RepoPath`、backend は共有 state バケット。
- Lambda 本体 `POST /v1/ingest`: ヘッダの ingest キーを照合し、JSON `{ "records": [...] }` を検証（件数・サイズ上限、スキーマバージョン、必須フィールド、未知フィールドの拒否または破棄）、各レコードを条件付き put で書き、`202 {accepted, duplicate}` を返す。
- `justfile` に `init`（アカウント ID から共有 state バケット名を組み立てて渡す）/ `plan` / `apply` / `destroy` / `export`（テーブルを JSONL に書き出す閲覧用）を置く。
- デプロイ後、エンドポイント URL と ingest キーを Step4 の組み込み既定値として確定する。
- apply 後、`temp/aws-conventions/README.md` の「完了の確認」を行い、`Repo`・`RepoPath` の値を aws-study の管理者（ユーザー）に伝える。

## 読むべきファイル

**AWS の共通規約に従うため（優先度: 高。`temp/aws-conventions/` が無ければ [概要](00-overview.md#aws-の共通規約)の手順で張る）**

- 読む: `temp/aws-conventions/README.md` — 必須の規約と「完了の確認」
- 読む: `temp/aws-conventions/tagging.md` — `default_tags` の書き方、タグが付かないリソースへの対処、確かめ方
- 読む: `temp/aws-conventions/state_backend.md` の「規約」「新しいルートに設定する」
- 読む: `temp/aws-conventions/templates/`（`provider.tf`・`backend.tf`・`backend/prod.hcl`・`backend.mk`）— 雛形。`backend.mk` の `init` は `justfile` に移す
- 読む: `temp/aws-conventions/domain.md`・`templates/domain.tf` — 01 で独自ドメインを使うと決めた場合だけ

**既存のインフラ慣習を確認するため（優先度: 高）**

- 読む: `infra/README.md`・`infra/AGENTS.md` — 置き場所・登録しない方針
- 読む: `site/openrouter-site/infra/` の `budget.tf`・`refresher.tf` — Budgets の通知と、Lambda・ロググループの書き方。タグ・backend・`aws_ce_cost_allocation_tag` は規約より前の形なので真似しない
- 読む: `infra/agent-log-archive/README.md`・`justfile`・`.gitignore` — plan を保存して destroy 0 のときだけ apply する手順（`tf_apply.py` は Azure 専用なので考え方だけ流用）
- 読む: `registry/local-configs.yaml` の infra 系エントリ — tfvars の宣言の書き方

**送信側との契約を確認するため（優先度: 中）**

- 読む: [04-telemetry-client.md](04-telemetry-client.md) の「レコード形式」 — Lambda の検証項目はこれと一致させる

## 触るファイル

### 新規

- `infra/skill-tools-telemetry/README.md` — 構成・コストの目安・初回手順・閲覧方法・削除方法
- `infra/skill-tools-telemetry/.gitignore` — tfstate・`.terraform/`・tfvars・tfplan・ビルドした zip
- `infra/skill-tools-telemetry/justfile`
- `infra/skill-tools-telemetry/terraform/provider.tf`・`backend.tf`・`main.tf`・`variables.tf`・`outputs.tf`・`terraform.tfvars.example`（独自ドメインを使うなら `domain.tf` も）
- `infra/skill-tools-telemetry/terraform/backend/prod.hcl` — `key`・`region`・`encrypt`・`use_lockfile` の 4 つだけを書き、コミットする
- `infra/skill-tools-telemetry/lambda/handler.py` — 標準ライブラリ + boto3（ランタイム同梱）だけで書く
- `infra/skill-tools-telemetry/tests/test_handler.py` — 検証ロジックの単体テスト（DynamoDB はスタブ）

### 変更

- `infra/README.md` — 中身の一覧に追加
- `infra/AGENTS.md` — 「AWS の共通規約」節を追加
- `registry/local-configs.yaml` — `infra/skill-tools-telemetry/terraform/terraform.tfvars` を宣言

## 決定事項・注意点／落とし穴

- **タグ**: `Repo = "AI-infra"`、`RepoPath = "AI-infra/skill-tools-telemetry"` を、`default_tags` に文字列リテラルで書く（`merge()` を使うなら最後の引数）。`Project`・`ManagedBy` も付ける。provider を足すとき（独自ドメイン用の別リージョンなど）は同じ `default_tags` を付ける。
- **ロググループ**: 収集 Lambda と、自動停止用の Lambda を作る場合はそれも、同名の `aws_cloudwatch_log_group` を保持期間付きで作り、関数側に `depends_on` を付ける。自動作成に任せると保持が無期限になり、タグも付かない。
- **コスト配分タグ**: `aws_ce_cost_allocation_tag` を作らない。Budget の `cost_filter` は `user:RepoPath$AI-infra/skill-tools-telemetry` で絞る。タグ付き費用の反映は最大 24 時間ほど遅れるので、Budget は即時の上限にならない。即時の上限は 1 日の件数上限が受け持つ。
- **認証の例外**: 規約（`access.md`）は公開 Web に IdP 認証を求めるが、収集 API は CLI からの無人送信で、返すのは件数だけ。ingest キー + 検証 + 上限で受け、データを読む口は公開しない（`export` は手元の AWS 認証で行う）。この理由を README に書く。
- テーブル設計（単一テーブル）: `pk = "<type>#<target>"`（例 `event#skills/plugins/x/SKILL.md`、`fb#web-lookup`）、`sk = "<ISO時刻>#<record id>"`。対象ごとの時系列取得ができる。イベントは TTL（例 400 日）、FB は TTL なし。重複判定は `attribute_not_exists(pk)` 条件付き put。
- **コスト上限（止める仕組み）**: (1) 1 日の受付件数上限 — DynamoDB のアトミックカウンタ（日付キー）を put 前に加算し、超えたら 429。(2) Budget 超過時の自動停止 — Budget Actions か SNS→小さな Lambda で収集 Lambda の予約同時実行を 0 にする（手動で戻す手順を README に書く）。(3) 予約同時実行を小さく（例 2）してスパイクを抑える。新規アカウントで予約できない場合は HTTP API のスロットリングに切り替える（01 で確認）。ペイロードは 64KB・50 レコード程度で拒否。
- Function URL は関数を作り直すと変わりうる。配布済みクライアントの組み込み既定値が無効になるので、関数の再作成を伴う変更（名前変更など）を避ける旨を README に書く（01 で独自ドメインを採用した場合はドメイン名を既定値にし、この制約は無くなる）。
- `required_version` は `backend.tf` に `>= 1.10.0` で一本化し、`provider.tf` には書かない（`use_lockfile` に必要）。`archive_file` を使うので `provider.tf` に `hashicorp/archive` も宣言する。
- ingest キーは公開リポジトリに埋め込まれる前提で、秘密として扱わない。キーのローテーションは tfvars の値を変えて apply、クライアント側は Step4 の既定値と環境変数で差し替える。
- CloudWatch Logs にリクエスト本文（FB 本文）を出さない。ログは件数・ステータス・エラー種別だけ。
- DynamoDB テーブルには `prevent_destroy` を付け、`destroy` レシピは明示的に外してから実行する手順を README に書く（FB を失わないため）。
- `terraform apply` はユーザーの承認を得てから実行する（課金リソースの作成）。保存した plan で destroy が 0 のときだけ適用する（agent-log-archive と同じ）。
- **state**: 共有 state バケットに `key = AI-infra/skill-tools-telemetry/prod/terraform.tfstate` で置く（当初案のローカル state は取りやめ）。state バケット・DynamoDB のロックテーブルを作らない。bucket 名・アカウント ID はどのファイルにも書かず、`justfile` の `init` が `aws sts get-caller-identity` から組み立てて `-backend-config` で渡す。`plan`・`apply`・`destroy`・`output` を使うレシピは `init` を前提に置く。共有バケットに届かないときは、新しいバケットを作らずに止めてユーザーに確認する。
- `.gitignore` の tfstate は、退避した state などを誤ってコミットしないために残す。`backend/prod.hcl` は除外しない。

## ルール更新ポイント

- `registry/local-configs.yaml`（このステップ）: tfvars の宣言（pre-commit / CI が検査）
- `infra/README.md`（このステップ）: 一覧に追加
- `infra/AGENTS.md`（このステップ）: 「AWS の共通規約」節。規約の場所（aws-study の `external/`。手元では `temp/aws-conventions/`）、`Repo = "AI-infra"`、`RepoPath = "AI-infra/<フォルダ>"`、共有 state バケット、apply / destroy / state の移行の前に確認を取ること

## 進め方

- **実行主体**: メインが実装。`apply` の前に plan の要約をユーザーに見せて承認を得る。
- **TODO化**: (1) Lambda 本体 + テスト、(2) Terraform + justfile + README + local-configs、(3) plan 承認 → apply → 規約の「完了の確認」→ エンドポイントを 04 に反映、の 3 TODO。
