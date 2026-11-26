---
type: Plan Step
status: implementing-in-progress
---

# Step 7: 管理 Web のデプロイ

> [05-prod-migration.md](05-prod-migration.md) と [06-nextjs-admin.md](06-nextjs-admin.md) の後。管理 Web を Cloud Run の別サービスにする。

## やること

ローカルで動いた管理 Web をイメージ化し、`dynamic-prompt-admin` としてデプロイする。本番 URL でサインイン、YAML 保存、語彙操作が通り、許可外メールは拒否される。

## 読むべきファイル

**ビルドコンテキスト（優先度: 高）**

- 読む: `mcps/dynamic_prompt/infra/Dockerfile` と `cloudbuild.yaml` — コンテキストは `mcps/` ルート。管理 Web の Dockerfile も同じコンテキストにし、`COPY` は `dynamic_prompt/admin-web/` から始める
- 読む: `mcps/dynamic_prompt/Taskfile.yml` と `taskfiles/cloud/` — タスク名と `project_id` の渡し方。ハードコードしたプロジェクト名を足さない
- 読む: `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — 既存サービスの URI を `MCP_SERVICE_URL` に使う

**06 が決めた環境変数（優先度: 高）**

- 読む: `mcps/dynamic_prompt/admin-web/.env.example` — Cloud Run の env と過不足がないこと
- 読む: `mcps/dynamic_prompt/infra/terraform/iam.tf` — 04 で作ったランタイム SA の書き方。管理 Web は別 SA にする

## 触るファイル

### 新規

- `mcps/dynamic_prompt/admin-web/Dockerfile` — Node 22。依存インストール、ビルド、standalone の実行ユーザー。待受は 8080
- `mcps/dynamic_prompt/admin-web/next.config.ts` — `output: "standalone"`
- `mcps/dynamic_prompt/infra/cloudbuild-admin-web.yaml` — イメージ名は Artifact Registry の `dynamic-prompt/admin`
- `mcps/dynamic_prompt/infra/terraform/cloud_run_admin.tf` — サービス `dynamic-prompt-admin`、専用 SA、最大インスタンス 5、メモリ 512Mi。env は 06 の一覧に加え `NODE_ENV=production`
- `mcps/dynamic_prompt/infra/terraform/iam_admin.tf` — `allUsers` の `run.invoker`、SA に `datastore.user`、プロンプトバケットへの `storage.objectAdmin`

### 変更

- `mcps/dynamic_prompt/infra/terraform/variables.tf` と `terraform.tfvars.example` — `admin_image`、`nextauth_secret`、管理用 Google クライアント ID / secret、`admin_service_url`。秘密にデフォルト値を置かない
- `mcps/dynamic_prompt/infra/terraform/outputs.tf` — `admin_service_url`
- `mcps/dynamic_prompt/taskfiles/cloud/admin.yml` — `cloud:admin:build`、`cloud:admin:deploy`、URL と疎通のタスク
- `mcps/dynamic_prompt/docs/INFRA.md`、`infra/AGENTS.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                              | 理由                                                                                                        |
| --------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 初回 apply は 2 回。1 回目は `admin_service_url` を仮値のまま上げ、出た URL を tfvars に書いて 2 回目で `NEXTAUTH_URL` を確定する | Cloud Run の URL は作ってみるまで確定しない。Auth.js は正しい `NEXTAUTH_URL` が無いとコールバックが合わない |
| OAuth クライアントは 06 で作った管理用のものに、本番の `/api/auth/callback/google` を追加する                                     | MCP 本体のクライアントと混ぜない                                                                            |
| `MCP_SERVICE_URL` は Terraform 上の既存サービス URI。`MCP_ADMIN_TOKEN` は 04 と同じ変数                                           | 管理 Web と MCP でトークンがずれると reload が 401 になる                                                   |
| 管理 Web の SA は MCP の SA と分ける。Firestore は `datastore.user`、バケットはオブジェクト管理者                                 | 画面用の権限を MCP ランタイムに足さない                                                                     |
| 公開 invoker は付ける。中の認可はアプリの許可リスト                                                                               | ログインページ自体は未認証で開く                                                                            |
| 問題が起きたら管理サービスだけを消す。MCP サービスは戻さない                                                                      | データ面は 05 で既に Firestore。管理 Web の有無は MCP の動作条件ではない                                    |
| `next build` には 06 の環境変数が要る。秘密はビルド時ダミーでよく、実行時の Cloud Run env が本番値                                | `src/auth.ts` が読み込み時に zod で検証する。変数が無いとイメージビルドが落ちる                             |

v2 に回すもの（このステップでは作らない）: YAML の世代による楽観ロック、管理操作の監査コレクション、件数の時系列、言語 YAML の新規作成 UI、管理 Web の CI。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/INFRA.md`: 管理サービスのビルド、2 回 apply、OAuth のリダイレクト追加、スモークの順を書く。
- `mcps/dynamic_prompt/infra/AGENTS.md`: `cloudbuild-admin-web.yaml` と管理用 Terraform を地図に足す。
- `mcps/dynamic_prompt/admin-web/README.md`: 本番 URL での確認項目をローカル手順の隣に短く足す。

## 実行中に判明した変更

2026-11-26: このプロジェクトには OAuth クライアントが既にある。新規クライアントは作らず、MCP と同じ ID とシークレットを管理 Web に入れる。既存クライアントへ本番の `/api/auth/callback/google` を追加する。

2026-11-26: コマンドは `infra/justfile` をやめ、パッケージルートの Taskfile に分けた。管理 Web は `task cloud:admin:build`、`task cloud:admin:deploy`、`task cloud:admin:url`、`task cloud:admin:check`、`task cloud:admin:open`。Terraform は `task cloud:terraform:*`（apply は MCP と管理 Web の両方に効く）。

## 進め方

- **実行主体**: メインのエージェント。イメージの push と apply は plan の差分が管理サービスに閉じていることを見てから行う。
- **TODO化**: 「Dockerfile と Cloud Build」「Terraform と Taskfile」「INFRA.md と本番スモーク」の 3 単位。2 回目の apply は URL が分かってから。
- **完了の確認**: 許可メールでダッシュボード、YAML 保存（MCP の設定が追従する）、語彙の 1 件編集が本番で通る。許可外は拒否。サインアウトでログインへ戻る。
