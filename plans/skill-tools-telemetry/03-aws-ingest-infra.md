---
type: Plan Step
status: implementing-in-progress
---

# Step 3: 収集 API（Lambda + DynamoDB）の Terraform と Lambda 本体

## 進捗

- [x] Lambda 本体 + テスト
- [x] Terraform + justfile + README + local-configs（`just plan` は 15 add / 0 change / 0 destroy）
- [ ] ユーザーの承認 → `just plan` → `just apply`（`infra/skill-tools-telemetry/` で実行）
- [ ] apply 後の確認:
  - `just info` の URL へ 1 件送って 202、同じ `id` の再送で `duplicate: 1`、キー違いで 403
  - コールドスタートの応答時間。Step4 のクライアントのタイムアウト（2 秒）に収まるか
  - 収集 Lambda の予約同時実行が 2 のまま（Budgets の作成時に通知が飛ぶと、停止用 Lambda が 0 にする）
  - 規約の「完了の確認」（タグの問い合わせ）
  - 試験で書いたレコードの削除
- [ ] URL と ingest キー（手元の `terraform.tfvars`）を [04-telemetry-client.md](04-telemetry-client.md) の既定値として書き、`Repo`・`RepoPath` の値を aws-study の管理者（ユーザー）に伝える

> [00-overview.md](00-overview.md) の続き。[01-research-aws-ingest.md](01-research-aws-ingest.md) の調査結果を前提にする（入口は Function URL、独自ドメインは使わない）。AWS の書き方はアカウント共通の規約 `temp/aws-conventions/` に従う（[概要の「AWS の共通規約」](00-overview.md#aws-の共通規約)）。

## やること

- `infra/skill-tools-telemetry/` を新設し、Terraform で次を作る: 収集 Lambda（`python3.14`・arm64・128MB・タイムアウト 5 秒・予約同時実行 2）、Function URL（`authorization_type = "NONE"`）、DynamoDB テーブル（オンデマンド・TTL 有効）、CloudWatch Logs のロググループ（7 日保持）、IAM ロール（テーブルへの PutItem と、カウンタ用の UpdateItem のみ）、AWS Budgets（`RepoPath` タグで絞った月額 1 USD）、SNS トピックと停止用 Lambda（自動停止）。
- タグと state を規約どおりに設定する: provider の `default_tags` に `Repo`・`RepoPath`、backend は共有 state バケット。
- Lambda 本体 `POST /v1/ingest`: ヘッダの ingest キーを照合し、JSON `{ "records": [...] }` を検証（件数・サイズ上限、スキーマバージョン、必須フィールド、未知フィールドの拒否または破棄）、1 日の上限カウンタを加算してから各レコードを条件付き put で書き、`202 {accepted, duplicate, rejected}` を返す。不正なレコードは `rejected` に入れ、残りは書く。
- `justfile` に `init`（アカウント ID から共有 state バケット名を組み立てて渡す）/ `plan` / `apply` / `destroy` / `export`（テーブルを JSONL に書き出す閲覧用）を置く。
- デプロイ後、エンドポイント URL と ingest キーを Step4 の組み込み既定値として確定する。
- apply 後、`temp/aws-conventions/README.md` の「完了の確認」を行い、`Repo`・`RepoPath` の値を aws-study の管理者（ユーザー）に伝える。

## 読むべきファイル

**AWS の共通規約に従うため（優先度: 高。`temp/aws-conventions/` が無ければ [概要](00-overview.md#aws-の共通規約)の手順で張る）**

- 読む: `temp/aws-conventions/README.md` — 必須の規約と「完了の確認」
- 読む: `temp/aws-conventions/tagging.md` — `default_tags` の書き方、タグが付かないリソースへの対処、確かめ方
- 読む: `temp/aws-conventions/state_backend.md` の「規約」「新しいルートに設定する」
- 読む: `temp/aws-conventions/templates/`（`provider.tf`・`backend.tf`・`backend/prod.hcl`・`backend.mk`）— 雛形。`backend.mk` の `init` は `justfile` に移す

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
- `infra/skill-tools-telemetry/justfile`・`scripts/manage.py` — `init`・`plan`・`apply`・`export` の本体は OS に依らないよう Python に置く
- `infra/skill-tools-telemetry/terraform/provider.tf`・`backend.tf`・`main.tf`・`budget.tf`・`variables.tf`・`outputs.tf`・`terraform.tfvars.example`
- `infra/skill-tools-telemetry/terraform/backend/prod.hcl` — `key`・`region`・`encrypt`・`use_lockfile` の 4 つだけを書き、コミットする
- `infra/skill-tools-telemetry/lambda/handler.py` — 標準ライブラリ + boto3（ランタイム同梱）だけで書く
- `infra/skill-tools-telemetry/lambda/stopper.py` — SNS の通知を受け、収集 Lambda の予約同時実行を 0 にする
- `infra/skill-tools-telemetry/tests/test_handler.py`・`test_stopper.py`・`test_manage.py` — 検証・上限・停止の単体テスト（AWS はスタブ）

### 変更

- `infra/README.md` — 中身の一覧に追加
- `infra/AGENTS.md` — 「AWS の共通規約」節を追加
- `registry/local-configs.yaml` — `infra/skill-tools-telemetry/terraform/terraform.tfvars` を宣言

## 決定事項・注意点／落とし穴

- **タグ**: `Repo = "AI-infra"`、`RepoPath = "AI-infra/skill-tools-telemetry"` を、`default_tags` に文字列リテラルで書く（`merge()` を使うなら最後の引数）。`Project`・`ManagedBy` も付ける。provider を足すときは同じ `default_tags` を付ける。
- **ロググループ**: 収集 Lambda と停止用 Lambda の両方について、同名の `aws_cloudwatch_log_group` を保持期間付きで作り、関数側に `depends_on` を付ける。自動作成に任せると保持が無期限になり、タグも付かない。
- **コスト配分タグ**: `aws_ce_cost_allocation_tag` を作らない。Budget の `cost_filter` は `user:RepoPath$AI-infra/skill-tools-telemetry` で絞る。タグ付き費用の反映は最大 24 時間ほど遅れるので、Budget は即時の上限にならない。即時の上限は予約同時実行と 1 日の書き込み上限が受け持つ。
- **認証の例外**: 規約（`access.md`）は公開 Web に IdP 認証を求めるが、収集 API は CLI からの無人送信で、返すのは件数だけ。ingest キー + 検証 + 上限で受け、データを読む口は公開しない（`export` は手元の AWS 認証で行う）。この理由を README に書く。
- テーブル設計（単一テーブル）: `pk = "<type>#<target>"`（例 `event#skills/plugins/x/SKILL.md`、`fb#web-lookup`）、`sk = "<ISO時刻>#<record id>"`。対象ごとの時系列取得ができる。イベントは TTL（例 400 日）、FB は TTL なし。重複判定は `attribute_not_exists(pk)` 条件付き put。
- **コスト上限（止める仕組み）**:
  1. 予約同時実行 2。最大 20 RPS になり、超過分は Lambda が 429 を返す。上限まで叩かれ続けた場合の試算は約 19 USD/月。
  2. 1 日の書き込み上限（初期値 5,000 単位。1 単位 = 1 KB）。DynamoDB の書き込みは 1 KB 単位の課金なので、件数ではなく各レコードのサイズを 1 KB 単位で切り上げた合計で数える。日付（UTC）キーの項目を put の前に条件付き UpdateItem で加算し、超えるなら何も書かずに 429 を返す。カウンタの項目にも TTL を付ける。
  3. Budget 超過時の自動停止。実績（`ACTUAL`）100% の通知を SNS で停止用 Lambda に渡し、収集 Lambda の予約同時実行を 0 にする。同じ通知をメールにも送る。予測（`FORECASTED`）では止めない。
- **拒否を安くする**: ingest キー・サイズ（64KB）・件数（50）・スキーマの検証は DynamoDB に触る前に行う。条件付き書き込みは失敗しても課金されるので、上限に達したらその日付をメモリに覚え、同じ実行環境ではカウンタを更新せずに 429 を返す。
- **自動停止の注意**: Budget の更新は 1 日最大 3 回で、止まるまで数日分の費用は出うる。実績の通知は予算期間に 1 回だけなので、月の途中で再開するとその月はもう自動では止まらない。再開は `just plan` → `just apply`（予約同時実行が 2 に戻る）。停止中に別の変更を apply しても再開してしまう。いずれも README に書く。
- SNS トピックのポリシーで `budgets.amazonaws.com` に `SNS:Publish` を許可し、`aws:SourceAccount` で絞る（アカウント ID は data source で取る）。トピックは暗号化しない（KMS キーの費用と権限が増えるだけで、通知に秘密は無い）。停止用 Lambda の権限は、収集 Lambda への `lambda:PutFunctionConcurrency` とログだけ。
- Function URL は、関数か URL 設定を作り直すと変わり、元には戻せない。配布済みクライアントの組み込み既定値が無効になるので、`aws_lambda_function`（収集用）と `aws_lambda_function_url` に `prevent_destroy` を付け、再作成を伴う変更（名前変更など）を避ける旨を README に書く。
- **Function URL の権限**: 公開には `lambda:InvokeFunctionUrl` と `lambda:InvokeFunction`（`InvokedViaFunctionUrl` 条件付き）の両方が要る。`aws_lambda_function_url` が作成時に自動で付けるので、`aws_lambda_permission` を重ねて書かない。
- **ログの費用**: `logging_config` を `log_format = "JSON"`・`system_log_level = "WARN"` にする。既定のままだと呼び出しごとにシステムログが出て、大量に叩かれたときの取り込み費用が Lambda 本体と同程度になる。
- `required_version` は `backend.tf` に `>= 1.10.0` で一本化し、`provider.tf` には書かない（`use_lockfile` に必要）。`archive_file` を使うので `provider.tf` に `hashicorp/archive` も宣言する。
- ingest キーは公開リポジトリに埋め込まれる前提で、秘密として扱わない。キーのローテーションは tfvars の値を変えて apply、クライアント側は Step4 の既定値と環境変数で差し替える。
- CloudWatch Logs にリクエスト本文（FB 本文）を出さない。ログは件数・ステータス・エラー種別だけ。キー不一致・検証エラー・上限超過など、外部から大量に起こせる拒否は 1 件ごとにログを出さない。
- DynamoDB テーブルには `prevent_destroy` を付け、`destroy` レシピは明示的に外してから実行する手順を README に書く（FB を失わないため）。
- `terraform apply` はユーザーの承認を得てから実行する（課金リソースの作成）。保存した plan で destroy が 0 のときだけ適用する（agent-log-archive と同じ）。
- **state**: 共有 state バケットに `key = AI-infra/skill-tools-telemetry/prod/terraform.tfstate` で置く（当初案のローカル state は取りやめ）。state バケット・DynamoDB のロックテーブルを作らない。bucket 名・アカウント ID はどのファイルにも書かず、`scripts/manage.py` の `init` が `aws sts get-caller-identity` から組み立てて `-backend-config` で渡す。`plan`・`apply`・`destroy`・`output` を使うレシピは `init` を前提に置く。共有バケットに届かないときは、新しいバケットを作らずに止めてユーザーに確認する。
- `.gitignore` の tfstate は、退避した state などを誤ってコミットしないために残す。`backend/prod.hcl` は除外しない。

## 計画との差分

- Step1 の結果（2026-12-19）: 入口・ランタイム・予約同時実行・予算額を確定し、HTTP API・独自ドメイン・Budget Actions の分岐を削除した。1 日の上限を件数から書き込み単位に変え、停止用 Lambda、ログレベル、Function URL の権限と `prevent_destroy` を足した。
- 実装（2026-12-19）: 応答に `rejected` を足し、202 ならバッチ全件が処理済みになる形にした（不正な 1 件が以後の送信を詰まらせないため）。`apply` は保存済みの plan だけを適用する（承認した内容と適用する内容を一致させるため）。FB 本文の上限を 32 KB、`at` の範囲を 2024-01-01 から 1 日先までにした。Step4 の「レコード形式」と「決定事項」に反映済み。

## ルール更新ポイント

- `registry/local-configs.yaml`（このステップ）: tfvars の宣言（pre-commit / CI が検査）
- `infra/README.md`（このステップ）: 一覧に追加
- `infra/AGENTS.md`（このステップ）: 「AWS の共通規約」節。規約の場所（aws-study の `external/`。手元では `temp/aws-conventions/`）、`Repo = "AI-infra"`、`RepoPath = "AI-infra/<フォルダ>"`、共有 state バケット、apply / destroy / state の移行の前に確認を取ること

## 進め方

- **実行主体**: メインが実装。`apply` の前に plan の要約をユーザーに見せて承認を得る。
- **TODO化**: (1) Lambda 本体 + テスト、(2) Terraform + justfile + README + local-configs、(3) plan 承認 → apply → 規約の「完了の確認」→ エンドポイントを 04 に反映、の 3 TODO。
