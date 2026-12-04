---
type: Plan Step
status: implementing-in-progress
---

# Step 4: Firestore のインフラ

> [02-firestore-impl.md](02-firestore-impl.md) と [03-admin-rest-api.md](03-admin-rest-api.md) の後。このステップの apply 後も MCP は SQLite のまま動かす。`DATA_BACKEND` は [05-prod-migration.md](05-prod-migration.md) で付ける。

## やること

本番プロジェクトに Firestore（Native、リージョンは既存の `region`）、ランタイムへの `datastore.user`、Cloud Run の `MCP_ADMIN_TOKEN` を Terraform で足す。複合インデックスは作らない。

## 読むべきファイル

**今の Cloud Run と権限（優先度: 高）**

- 読む: `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — env とボリューム。サービスアカウントの指定が無い（デフォルトの Compute SA で動いている）
- 読む: `mcps/dynamic_prompt/infra/terraform/iam.tf` — いま付いているのは `allUsers` の `run.invoker` だけ
- 読む: `mcps/dynamic_prompt/infra/terraform/main.tf` — 有効化している API。`firestore.googleapis.com` が無ければ足す
- 読む: `mcps/dynamic_prompt/docs/INFRA.md` — 初回デプロイ順。プロジェクト ID の取り方

**文書形（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/firestore_repo.py` — 絞り込みは取得後の Python。複合インデックスを足すクエリは無い

## 触るファイル

### 新規

- `mcps/dynamic_prompt/infra/terraform/firestore.tf` — `(default)` データベース。`location_id = var.region`、`FIRESTORE_NATIVE`、delete protection

### 変更

- `mcps/dynamic_prompt/infra/terraform/variables.tf` — `mcp_admin_token`（sensitive、値のデフォルトは置かない）
- `mcps/dynamic_prompt/infra/terraform/terraform.tfvars.example` — トークンのプレースホルダ。実値は gitignore の `terraform.tfvars`
- `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — env に `MCP_ADMIN_TOKEN` と `GOOGLE_CLOUD_PROJECT`（値は `var.project_id`）。`DATA_BACKEND` は足さない。`max_instance_count = 1` と `/data` マウントは維持
- `mcps/dynamic_prompt/infra/terraform/iam.tf` — ランタイム SA に `roles/datastore.user`
- `mcps/dynamic_prompt/docs/INFRA.md`、`infra/terraform/AGENTS.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                        | 理由                                                                                                                                                                                                                                                           |
| ----------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| データベースリソースは Terraform 管理にする。既にコンソールで作ってある場合は import する                   | プロジェクトに `(default)` は 1 つ。二重作成で apply が失敗する                                                                                                                                                                                                |
| delete protection を付ける。ロールバックで `terraform destroy` しない                                       | 失敗しても DB は残す。戻すなら env の `MCP_ADMIN_TOKEN` を外して再 apply する                                                                                                                                                                                  |
| 専用のランタイム SA を新設し、Cloud Run の `service_account` にそれを指定してから `datastore.user` を付ける | 現状 SA 指定が無く、デフォルト Compute SA にデータストア権限を足すとプロジェクト内の他の利用へ権限が広がる。リソース名は既存の `google_cloud_run_v2_service.app` に合わせ、`google_service_account.mcp` という未存在の名前は使わない                           |
| 複合インデックス用の tf は作らない                                                                          | Step 2 がフィルタとソートを Python で行っている。06 の一覧も同じ前提（取得してから絞る）。Firestore に複合条件を投げ始めたときにだけインデックスを足す                                                                                                         |
| インデックスのビルド完了は 05 の着手条件にしない                                                            | 作るインデックスが無い。05 の前に確認するのはデータベースの存在と IAM                                                                                                                                                                                          |
| `mcp_admin_token` は `openssl rand -hex 32` 相当の乱数。tfvars に置き、リポジトリにコミットしない           | 03 の Bearer と 07 の管理 Web が同じ値を共有する                                                                                                                                                                                                               |
| 専用 SA にバケットの `roles/storage.objectUser` も付ける                                                    | いまのランタイムはデフォルト Compute SA の `roles/editor`。SA を切り替えると `/data` への書き込みと `PROMPTS_URI` の読み書きが無権限になる。Cloud Run の GCS ボリューム文書は書き込みに `objectUser` を求めている。プロジェクト全体の `objectAdmin` にはしない |

## 計画との差分

Step 2 の実装を読んだ結果、当初候補にしていた複合インデックスは不要になった。新規ファイルから `firestore_indexes.tf` を外し、05 の着手条件からもインデックスビルドを外した。

実行開始時、Firestore API はこのプロジェクトで未使用で、データベースは無かった（import 不要）。ランタイム SA は未指定で、デフォルト Compute SA が `roles/editor` を持っていた。専用 SA へ切り替えるため、`iam.tf` にバケット限定の `roles/storage.objectUser` を足した。

apply は 5 追加・1 更新（Cloud Run は in-place）・0 削除。データベースは Native、delete protection 有効、リージョンは `region`。Cloud Run は専用 SA、`DB_PATH=/data/vocab.db`、`GOOGLE_CLOUD_PROJECT`、`MCP_ADMIN_TOKEN`。`DATA_BACKEND` は無い。`GET /health` は 200、`GET /api/pending` は 200。`GET /admin/api/health` は Bearer ありでも 404。稼働中イメージは admin ルートを含まない（Step 3 のコードは未コミットで、このステップではビルドしていない）。200 を確認するまでこのステップは完了にしない。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/INFRA.md`: Firestore データベース、ランタイム SA、`MCP_ADMIN_TOKEN` を表に足す。`DATA_BACKEND` はまだ sqlite である旨を書く。
- `mcps/dynamic_prompt/infra/terraform/AGENTS.md`: `firestore.tf` を地図に足す。`max_instance_count = 1` の注記は 05 まで SQLite 理由のまま残す。

## 進め方

- **実行主体**: メインのエージェントが HCL を書き、`task cloud:terraform:plan` の差分を見てから apply する。apply は本番プロジェクトを変えるので、plan の追加リソースが Firestore・IAM・env に限ることを確認してから実行する。
- **TODO化**: 「firestore.tf と SA」「env と example」「INFRA.md」の 3 コミット。apply は最後のコミットの後、別作業として記録する。
- **完了の確認**: `task cloud:terraform:plan` がエラー無し。apply 後にデータベースが Native で存在する。Cloud Run にトークン env がある。`GET /health` は 200 のまま、MCP ツールは SQLite のデータを返す。トークン付き `GET /admin/api/health` は 200。
