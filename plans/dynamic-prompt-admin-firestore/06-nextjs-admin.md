---
type: Plan Step
status: implementing-done
---

# Step 6: Next.js 管理 Web（ローカル）

> [02-firestore-impl.md](02-firestore-impl.md) と [03-admin-rest-api.md](03-admin-rest-api.md) の後。デプロイは [07-admin-deploy.md](07-admin-deploy.md)。04・05 とは並行してよい。

## やること

`dynamic_prompt/admin-web/` に Next.js（App Router、TypeScript）の管理画面を作り、ローカルのエミュレータとローカル MCP に対して次が動くまで仕上げる。

- Google サインイン。許可リスト外は拒否
- `/dashboard` で語彙の状態別件数
- `/configs` で GCS 上の YAML を編集し、保存時に MCP の reload-config を呼ぶ
- `/vocabulary` で語彙のフィルタ、編集、削除

## 読むべきファイル

**MCP 側の契約（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py` — reload のパス、Bearer、成功時のステータス
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/firestore_repo.py` — 語彙ドキュメントの ID と、更新してよいフィールド（`status` と `context`）
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/prompts/` — 編集を許す YAML の種類（`user_config.yaml`、`app_config.yaml`、`instructions.yaml`、`languages/`）

**既存の OAuth とバケット（優先度: 中）**

- 読む: `mcps/dynamic_prompt/infra/terraform/OAUTH_FLOW.md` — MCP 本体の OAuth とは別クライアントにすること
- 読む: `mcps/dynamic_prompt/infra/terraform/storage.tf` — プロンプトのバケットとプレフィックス `prompts`
- 読む: アンブレラ `registry/local-configs.yaml` — `.env` を見本だけコミットする宣言の書き方

## 触るファイル

### 新規

- `mcps/dynamic_prompt/admin-web/` — Next.js プロジェクト。パッケージマネージャは pnpm。`package.json` に `packageManager` を書く
- 依存: `next-auth`（Auth.js v5）、`@monaco-editor/react`、`js-yaml`、`zod`、`firebase-admin`、`@google-cloud/storage`
- `admin-web/.env.example` — `NEXTAUTH_URL`、`NEXTAUTH_SECRET`、Google クライアント、`ALLOWED_EMAILS`、`MCP_SERVICE_URL`、`MCP_ADMIN_TOKEN`、`GOOGLE_CLOUD_PROJECT`、プロンプトのバケットとプレフィックス、任意の `FIRESTORE_EMULATOR_HOST`
- `admin-web/src/env.ts` — 起動時に zod で検証。`NEXTAUTH_SECRET` は 16 文字以上。許可リストは空なら全員拒否（MCP 本体の空リストとは意味が違う）
- `admin-web/src/auth.ts` と `app/api/auth/[...nextauth]/route.ts`、`src/proxy.ts` — Google プロバイダ、JWT セッション。`signIn` で許可リストを見る。保護対象から `login` と `api/auth` を外す。Next.js 16 では計画時の `middleware.ts` が `proxy.ts`（エクスポート名 `proxy`）
- `admin-web/src/lib/firestore.ts` — Admin SDK。エミュレータは `FIRESTORE_EMULATOR_HOST` に従う
- `admin-web/src/lib/gcs.ts`、`admin-web/src/lib/mcp-client.ts` — 保存後に reload を呼び、失敗しても保存結果は成功のままログへ残す（キャッシュは TTL で遅れて更新される）
- 画面: `/login`、`/(app)/dashboard`、`/(app)/configs`、`/(app)/configs/[...path]`、`/(app)/vocabulary`
- API: `PUT /api/configs/[...path]`（パス許可、`..` 拒否、YAML として解析してから保存、保存後に reload）、`PATCH` と `DELETE` の `/api/vocab/[id]`
- 開発用 OAuth クライアントのリダイレクト URI: `http://localhost:3000/api/auth/callback/google`。本番 URI は 07 で足す

### 変更

- アンブレラ `registry/local-configs.yaml` — `admin-web/.env` と `.env.example`
- `mcps/dynamic_prompt/AGENTS.md` — `admin-web/` を地図に足す

## 決定事項・注意点／落とし穴

| 決定                                                                                                                | 理由                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| 認証は Auth.js の Google プロバイダ。MCP の FastMCP `GoogleProvider` とはクライアントを分ける                       | リダイレクト URI と画面が別サービスになる                                                                                   |
| 許可リストはメールの小文字一致。空なら全拒否                                                                        | 管理画面を誤って公開しない。MCP 側の「空なら制限なし」をコピーしない                                                        |
| YAML の保存先パスは許可プレフィックスだけ。`..` を含むパスは 400。解析に失敗した YAML も 400 で GCS に書かない      | 任意オブジェクトの上書きと、壊れた設定の配信を防ぐ                                                                          |
| 語彙ドキュメントの ID は `{lang}__{word}`。一覧と件数は取得してから絞る。`where` を重ねた複合クエリは投げない       | Step 2 が複合インデックスを作らない前提で動いている。管理画面が複合クエリを始めると 04 で不要にしたインデックスが必要になる |
| 語彙の ID は Step 2 が決めた自然キー。PATCH で触ってよいのは `status` と `context`。`created_at` は書き直さない     | 単語そのものを画面から改名しない。Python 側は `created_at` を Timestamp で読み、表示時に `YYYY-MM-DD HH:MM:SS` へ戻す       |
| ローカル確認は Firestore エミュレータ + `DATA_BACKEND=firestore` の MCP（`MCP_ADMIN_TOKEN` 付き、HTTP）+ `pnpm dev` | 本番 Firestore に開発中の編集を書かない                                                                                     |
| 保護の入口は Next.js 16 の `src/proxy.ts`（計画時の `middleware.ts`）                                               | Next.js 16 で middleware は proxy に改名された。除外範囲は `login` と `api/auth` のまま                                     |
| `next-auth` は `5.0.0-beta.32`                                                                                      | `latest` は v4。計画の Auth.js v5 は beta タグにある                                                                        |
| `.env.local` は gitignore。見本だけ追跡する                                                                         | [repo-layout](../../maintenance/docs/repo-layout.md) のローカル設定ファイル                                                 |

画面の骨格はサーバコンポーネントでセッションを見て、無ければ `/login` へ送る。エディタと語彙テーブルの操作部分だけクライアントコンポーネントにする。

## 計画との差分

Step 2 完了後の文書形に合わせ、語彙 ID を `{lang}__{word}` に固定し、一覧は複合クエリにしない、と決定事項へ追記した。Python の Protocol に語彙削除は無い。削除とフィールド更新は管理 Web の Admin SDK が Firestore を直接書く。

Next.js 16 では `middleware.ts` が `src/proxy.ts` になっている。`next-auth` の latest は v4 のため、Auth.js v5 は `5.0.0-beta.32` を使う。YAML はパースできることに加え、マッピングでないもの（配列・スカラー・空）も 400 にして GCS に書かない。

## ルール更新ポイント

- アンブレラ `registry/local-configs.yaml`: `admin-web/.env` / `.env.example` を同じコミットで宣言する。
- `mcps/dynamic_prompt/AGENTS.md`: 管理 Web の起動（エミュレータ、MCP、`pnpm dev`）を短く書く。詳細手順は `admin-web/README.md`（日本語）に置く。
- `mcps/dynamic_prompt/.dockerignore` と `.gcloudignore`: ローカルの `admin-web/.env*` と `node_modules` が MCP イメージに入らないことを確認する。管理 Web イメージは 07 の別 Dockerfile が作る。

## 進め方

- **実行主体**: メインのエージェント。認証・GCS・Firestore の接続を先に通し、画面はそれに乗せる。
- **TODO化**: 「プロジェクトと env・認証」「ダッシュボードと語彙」「YAML 編集と reload」の 3 コミット。
- **完了の確認**: 許可メールでダッシュボードへ入れる。許可外は拒否される。YAML を保存すると MCP ログに reload が出て、不正な YAML は 400。語彙の編集と削除がエミュレータに残る。本番の Cloud Run は触らない。
