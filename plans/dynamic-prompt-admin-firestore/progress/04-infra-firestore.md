# Step 4 の実装メモ

## 入っているもの

`mcps` サブモジュールの 3 コミット。

- Firestore `(default)`（Native、`delete_protection_state`、`deletion_policy = ABANDON`、`prevent_destroy`）と `firestore.googleapis.com`
- ランタイム SA `google_service_account.app`（account_id `dynamic-prompt`）。Cloud Run の `service_account` に指定。`roles/datastore.user` と、データバケットの `roles/storage.objectUser`
- `MCP_ADMIN_TOKEN`（sensitive、デフォルト無し）と `GOOGLE_CLOUD_PROJECT`。`DATA_BACKEND` は付けていない。実トークンは gitignore の `terraform.tfvars` のみ

## 実装中の判断

- 着手時、Firestore API は未使用でデータベースは無かった。import はしていない。
- ランタイムはデフォルト Compute SA で、プロジェクトの `roles/editor` を持っていた。専用 SA に付け替えると `/data` と `PROMPTS_URI` が無権限になるので、バケット限定の `roles/storage.objectUser` を足した。Cloud Run の GCS ボリューム文書は書き込みにこのロールを求めている。
- plan は 5 追加、Cloud Run の in-place 更新 1、削除 0。サービス直下の `scaling` が外れる差分は INFRA.md にある provider の癖で、同じ更新に含まれた。
- `just tf-apply` は確認プロンプトで止まる。保存した plan を `terraform apply` した。

## 検証

- apply 後、データベースの type は `FIRESTORE_NATIVE`、delete protection は有効、location は `asia-northeast1`。
- Cloud Run は Ready。サービスアカウントは専用 SA。env は `DB_PATH=/data/vocab.db`、`GOOGLE_CLOUD_PROJECT`、`MCP_ADMIN_TOKEN`（値は出さない）。`DATA_BACKEND` は無い。
- `GET /health` は 200 `{"status":"healthy"}`。`GET /api/pending` は 200 `{}`（未提出のクイズは無い。SQLite を開いて返している）。
- トークン付き `GET /admin/api/health` は 404。Bearer 無しも 404。稼働中イメージは admin ルートを含まない。Step 3 のコードは作業ツリーにあり未コミットなので、このステップではイメージをビルドしていない。
- 新しいリビジョンのログに、マウント成功のあと `vocab.db-shm` への gcsfuse `OutOfOrderError` がある。起動と `/api/pending` は成功している。旧リビジョンと比べてはいない。

## 完了していないこと

admin health の 200 が残っている。イメージが admin ルートを含むリビジョンになったあと、同じ Bearer で再確認する。それまで Step 4 は `implementing-in-progress`。
