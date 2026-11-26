---
type: Plan Step
status: ready
---

# Step 4: Firestore のインフラ

> [02-firestore-impl.md](02-firestore-impl.md) と [03-admin-rest-api.md](03-admin-rest-api.md) の後。このステップの apply 後も MCP は SQLite のまま動かす。`DATA_BACKEND` は [05-prod-migration.md](05-prod-migration.md) で付ける。

## やること

本番プロジェクトに Firestore（Native、リージョンは既存の `region`）と、Step 2 のクエリに必要な複合インデックス、ランタイムへの `datastore.user`、Cloud Run の `MCP_ADMIN_TOKEN` を Terraform で足す。

## 読むべきファイル

**今の Cloud Run と権限（優先度: 高）**

- 読む: `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — env とボリューム。サービスアカウントの指定が無い（デフォルトの Compute SA で動いている）
- 読む: `mcps/dynamic_prompt/infra/terraform/iam.tf` — いま付いているのは `allUsers` の `run.invoker` だけ
- 読む: `mcps/dynamic_prompt/infra/terraform/main.tf` — 有効化している API。`firestore.googleapis.com` が無ければ足す
- 読む: `mcps/dynamic_prompt/docs/INFRA.md` — 初回デプロイ順。プロジェクト ID の取り方

**インデックスが本当に要るか（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/firestore_repo.py` — `where` と `order_by` の組み合わせ。Python 側で絞っているクエリにインデックスを足さない

## 触るファイル

### 新規

- `mcps/dynamic_prompt/infra/terraform/firestore.tf` — `(default)` データベース。`location_id = var.region`、`FIRESTORE_NATIVE`、delete protection
- `mcps/dynamic_prompt/infra/terraform/firestore_indexes.tf` — 実装が複合条件を Firestore に投げているものだけ。候補は `unknown_words`（lang + status + reviewed_at、lang + created_at）、`quiz_sessions`（lang + created_at、submitted_at + scored_at）、`story_topics`（lang + created_at）

### 変更

- `mcps/dynamic_prompt/infra/terraform/variables.tf` — `mcp_admin_token`（sensitive、値のデフォルトは置かない）
- `mcps/dynamic_prompt/infra/terraform/terraform.tfvars.example` — トークンのプレースホルダ。実値は gitignore の `terraform.tfvars`
- `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — env に `MCP_ADMIN_TOKEN` と `GOOGLE_CLOUD_PROJECT`（値は `var.project_id`）。`DATA_BACKEND` は足さない。`max_instance_count = 1` と `/data` マウントは維持
- `mcps/dynamic_prompt/infra/terraform/iam.tf` — ランタイム SA に `roles/datastore.user`
- `mcps/dynamic_prompt/docs/INFRA.md`、`infra/terraform/AGENTS.md`

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| --- | --- |
| データベースリソースは Terraform 管理にする。既にコンソールで作ってある場合は import する | プロジェクトに `(default)` は 1 つ。二重作成で apply が失敗する |
| delete protection を付ける。ロールバックで `terraform destroy` しない | 失敗しても DB は残す。戻すなら env の `MCP_ADMIN_TOKEN` を外して再 apply する |
| 専用のランタイム SA を新設し、Cloud Run の `service_account` にそれを指定してから `datastore.user` を付ける | 現状 SA 指定が無く、デフォルト Compute SA にデータストア権限を足すとプロジェクト内の他の利用へ権限が広がる。リソース名は既存の `google_cloud_run_v2_service.app` に合わせ、`google_service_account.mcp` という未存在の名前は使わない |
| インデックスは Step 2 のクエリが要求するものだけ残す | 個人規模で Python 側に寄せた絞り込みに、使わない複合インデックスを並べない |
| インデックスのビルド完了を 05 の着手条件にする | ビルドは非同期で数分かかる。未完了のまま本番クエリを投げると失敗する |
| `mcp_admin_token` は `openssl rand -hex 32` 相当の乱数。tfvars に置き、リポジトリにコミットしない | 03 の Bearer と 07 の管理 Web が同じ値を共有する |

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/INFRA.md`: Firestore データベース、ランタイム SA、`MCP_ADMIN_TOKEN` を表に足す。`DATA_BACKEND` はまだ sqlite である旨を書く。
- `mcps/dynamic_prompt/infra/terraform/AGENTS.md`: `firestore.tf` を地図に足す。`max_instance_count = 1` の注記は 05 まで SQLite 理由のまま残す。

## 進め方

- **実行主体**: メインのエージェントが HCL を書き、`just tf-plan` の差分を見てから apply する。apply は本番プロジェクトを変えるので、plan の追加リソースが Firestore・IAM・env に限ることを確認してから実行する。
- **TODO化**: 「firestore.tf と SA」「env と example」「INFRA.md」の 3 コミット。apply は最後のコミットの後、別作業として記録する。
- **完了の確認**: `just tf-plan` がエラー無し。apply 後にデータベースが Native で存在する。インデックスを作った場合はビルド完了。Cloud Run にトークン env がある。`GET /health` は 200 のまま、MCP ツールは SQLite のデータを返す。トークン付き `GET /admin/api/health` は 200。
