---
type: Plan
status: implementing-in-progress
order: 1/2
blocks:
  - ../dynamic-prompt-quiz-access/00-overview.md # Step 02 と Step 06 の完了後に着手可。Step 07 は着手条件にしない
---

## 実装ステータス

- [x] [01-repository-layer.md](01-repository-layer.md) — リポジトリ層（呼び出し側をインタフェース経由にする）
- [x] [02-firestore-impl.md](02-firestore-impl.md) — Firestore 実装、移行スクリプト、エミュレータテスト
- [x] [03-admin-rest-api.md](03-admin-rest-api.md) — 管理 REST API と `ConfigSource.write_text`
- [x] [04-infra-firestore.md](04-infra-firestore.md) — Terraform で Firestore・IAM・管理トークン
- [x] [05-prod-migration.md](05-prod-migration.md) — 本番データ移行と `DATA_BACKEND=firestore`
- [x] [06-nextjs-admin.md](06-nextjs-admin.md) — Next.js 管理 Web（ローカル確認まで）
- [ ] [07-admin-deploy.md](07-admin-deploy.md) — 管理 Web の Cloud Run デプロイ

# dynamic_prompt の管理 Web と Firestore 移行 - 概要

MCP サーバーに、Google 認証で保護した管理者用 Web（Next.js）を足す。同時にデータストアを SQLite から Firestore に移し、複数サービスからの同時アクセスを安全にする。対象パッケージは [dynamic_prompt](../../mcps/dynamic_prompt/AGENTS.md)。

## 要件

- 呼び出し側（ツール、クイズ UI、起動）はバックエンドを知らず、リポジトリインタフェースだけを使う。既定は SQLite のまま。
- `DATA_BACKEND=firestore` で同じツールが Firestore に対して動く。移行スクリプトは件数を突き合わせ、不一致なら失敗する。
- 管理 Web から YAML 保存後に、MCP の設定キャッシュを即時破棄できる（Bearer トークン付き REST）。
- 管理 Web は許可リスト内の Google アカウントだけが入れる。ダッシュボード、YAML 編集、語彙の閲覧・編集・削除ができる。
- 本番切替の前に SQLite を GCS へ退避する。切替後も旧ファイルは 1 週間以上残す。

## 実装ステップ

1. [01-repository-layer.md](01-repository-layer.md) — 挙動を変えずにデータアクセスを隠す → [progress/01-repository-layer.md](progress/01-repository-layer.md)
2. [02-firestore-impl.md](02-firestore-impl.md) — Firestore 実装と移行スクリプト（ローカルのエミュレータまで） → [progress/02-firestore-impl.md](progress/02-firestore-impl.md)
3. [03-admin-rest-api.md](03-admin-rest-api.md) — `reload-config` / `health` と YAML 書き込み
4. [04-infra-firestore.md](04-infra-firestore.md) — 本番 Firestore のプロビジョン。このステップではまだ SQLite のまま起動する
5. [05-prod-migration.md](05-prod-migration.md) — バックアップ、移行、`DATA_BACKEND=firestore` への切替
6. [06-nextjs-admin.md](06-nextjs-admin.md) — 管理 Web のローカル実装
7. [07-admin-deploy.md](07-admin-deploy.md) — 管理 Web を別 Cloud Run サービスとして出す

03 は 01 と並行できた。最短は 01 → 02 → 03 → 04 → 05 → 06 → 07。06 は 02 と 03 の後なら 04・05 と並行してよい。07 は 05 と 06 の後。

## 主要な決定事項

| 決定                                                                                                      | 理由                                                                                                     |
| --------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| 本番の切替（05）まで `DATA_BACKEND` は付けない。既定は `sqlite`                                           | Firestore にデータが入る前に参照先を変えると空のストアを読む                                             |
| Cloud Run の `max_instance_count = 1` と `/data` マウントは 05 の切替後も残す                             | `/data/.fastmcp` が `FASTMCP_HOME`。SQLite ファイルを外してもボリュームは要る                            |
| プロジェクト ID は `terraform.tfvars` の `project_id` を使う。文書や HCL に特定のプロジェクト名を書かない | [INFRA.md](../../mcps/dynamic_prompt/docs/INFRA.md) の現行。旧計画の `dynamic-prompt-mcp` 固定は使わない |
| コマンドはアンブレラのルートで `uv run --package dynamic_prompt`。管理 Web のパッケージマネージャは pnpm  | このリポジトリは `npm` / `python` を直接使わない                                                         |
| Docker / Cloud Build のビルドコンテキストは `mcps/` のルート                                              | [dynamic_prompt の AGENTS.md](../../mcps/dynamic_prompt/AGENTS.md)。`COPY` の先頭に `mcps/` は付けない   |
| 05 は不可逆に近い。適用前に SQLite を GCS へコピーし、件数一致を確認してから切替える                      | 切替後に Firestore へ書いた分は SQLite に戻らない                                                        |
| Firestore データベースは delete protection を付ける。失敗しても DB 自体は消さない                         | プロジェクトに 1 つしか作れない。(default) を壊すと復旧が重い                                            |

## 変更/新規ファイル一覧

（各ファイルの役割は各ステップ）

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/` — Protocol、`sqlite_repo/` パッケージ、Firestore 実装、ファクトリ（01・02 済み）
- `mcps/dynamic_prompt/src/dynamic_prompt/migrate_to_firestore.py`
- `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py`、対応テスト
- `mcps/dynamic_prompt/infra/terraform/firestore.tf` — 複合インデックス用の tf は作らない（02 の実装が Python 側で絞る）
- `mcps/dynamic_prompt/admin-web/` — Next.js 管理 Web
- `mcps/dynamic_prompt/infra/cloudbuild-admin-web.yaml`、`cloud_run_admin.tf`、`iam_admin.tf`

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/tools.py`、`quiz_server.py`、`main.py`、`database.py`、`config_source.py`
- `mcps/dynamic_prompt/pyproject.toml`（`google-cloud-firestore`）
- `mcps/dynamic_prompt/infra/terraform/variables.tf`、`cloud_run.tf`、`iam.tf`、`outputs.tf`、`terraform.tfvars.example`
- `mcps/dynamic_prompt/Taskfile.yml` と `taskfiles/` — 手元とクラウド、MCP と管理 Web を分けたタスク。`infra/` には置かない
- `mcps/dynamic_prompt/docs/SCHEMA.md`、`docs/INFRA.md`、各 `AGENTS.md`
- アンブレラ `registry/local-configs.yaml`（管理 Web の `.env`）

## ルール更新ポイント

- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md` と `repo/AGENTS.md`（01・02）: リポジトリの入口とバックエンドの切り替えを書く。
- `mcps/dynamic_prompt/docs/SCHEMA.md`（01・02）: テーブル、Firestore のドキュメント形、移行スクリプト。
- `mcps/dynamic_prompt/docs/INFRA.md` と `infra/AGENTS.md`（04・05・07）: Firestore、`DATA_BACKEND`、管理 Web のデプロイ順。`max_instance_count = 1` の理由が SQLite 単一書き込みのままなら、切替後に理由を更新する。
- アンブレラ `registry/local-configs.yaml`（06）: `admin-web/.env` と `.env.example` の組。見本だけをコミットする。

## 計画との差分

2026-11-26 に、パッケージ内の `dynamic_prompt/plans/` からこのフォルダへ移した。Step 1〜5 は完了。Step 4 は Firestore Native、専用ランタイム SA、`MCP_ADMIN_TOKEN` に加え、管理ルートを含むイメージへ差し替え済み。Step 5 で本番は `DATA_BACKEND=firestore` になり、Cloud Run から `DB_PATH` を外した。`/data` マウントと `max_instance_count = 1` は残す。旧 SQLite はバケットの `_archived/` と、切替前スナップショットの `_backup/` にある。トークン付き `GET /admin/api/health` は Step 4 時点で 200。Step 3 は計画の触るファイルに加え、配線の正本 `docs/ARCHITECTURE.md` と `tests/AGENTS.md` も更新した。

SQLite 実装は単一ファイルではなく `repo/sqlite_repo/` パッケージになった。Firestore は複合インデックスを作らず、セッションと話題の ID は整数カウンタで、移行スクリプトは元の整数 ID をドキュメント ID として残す。04・05・06 の本文へ反映済み。根拠は progress。移設のときに pytest は再実行していない。

Step 6 の管理 Web は Next.js 16。保護の入口は `src/proxy.ts` で、`next-auth` は `5.0.0-beta.32`。許可メールでの画面入場は、実在する Google クライアントが手元に無く未確認。

後続の [dynamic-prompt-quiz-access](../dynamic-prompt-quiz-access/00-overview.md) は Step 02 と Step 06 の完了を着手条件にする。Step 07 が未完了でも実装は始められる。本番でそちらのゲートを使う前には、管理 Web が本番に出ていること。

## 進め方

- **TODO化**: ステップ 1 件を 1 TODO にする。各ステップの「進め方」に書いた単位が 1 コミット（`dynamic_prompt` はサブモジュールなので、中でコミットしてからアンブレラのポインタを更新する）。
- **着手順**: 01〜04 は完了。05 は 04 の後。06 は 03 の後なら 05 と並行可。07 は最後。
- **05 の前**: GCS 上の SQLite バックアップが取れていること、Firestore のインデックスビルドが終わっていること（インデックスを作った場合）を確認してから書き込む。
