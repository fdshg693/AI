# Step 6 実装メモ

## 実装メモ

- Next.js は 16.4.6。保護の入口は `src/proxy.ts`（`middleware.ts` は 16 で改名）。`next-auth` の latest は 4.24.15 なので、Auth.js v5 は `5.0.0-beta.32` を固定した。
- pnpm 11 は `package.json` の `pnpm` フィールドと `.npmrc` の一般設定を読まない。ビルドスクリプトの許可は `admin-web/pnpm-workspace.yaml` の `allowBuilds`。このファイルがあると、アンブレラの workspace に吸い込まれず `pnpm install` がこのディレクトリで完結する。
- OAuth の手順書は `infra/terraform/OAUTH_FLOW.md` ではなく `docs/OAUTH_FLOW.md`。MCP のコールバックは `/auth/callback`、管理 Web は `/api/auth/callback/google`。
- 言語コードを入れて `languages/<code>.yaml` を開く欄を付けた。未作成でも保存でオブジェクトを作れる。
- `pnpm dev`（`NODE_ENV=development`）は `FIRESTORE_EMULATOR_HOST` が無いと Firestore を開かない。

## 完了記録

- 完了範囲: `dynamic_prompt/admin-web/` にログイン、ダッシュボード、語彙、YAML 編集を追加した。許可リスト、パス検証、YAML 検証、保存後の reload、語彙の `status` / `context` 更新は実装済み。`registry/local-configs.yaml` に `.env` と `.env.example` を宣言し、MCP イメージの ignore に `admin-web` の `.env*` と `node_modules` を足した。本番の Cloud Run は変更していない。
- 検証結果: `pnpm test` は 14 件成功。語彙の更新と削除は Firestore エミュレータ（`127.0.0.1:8085`、プロジェクト `dynamic-prompt-mcp-test`）に対して `created_at` を保ったまま通った。ローカル MCP の `POST /admin/api/reload-config` は Bearer 一致で 202、ログは `admin reload-config (X-User-Email=dev@example.com)`。トークン無しは 401。未認証の `/dashboard` は `/login` へ、`/api/vocab` と `/api/configs` は 401。ログイン画面のボタンは Google の認可へ進む。実在する OAuth クライアントが無いため、許可メールでのダッシュボード入場と、GCS への YAML 書き込みはブラウザでは未実施。不正 YAML を書かないことは `saveConfigText` のテストで確認した。
- 計画との差分: あり。`middleware.ts` は `src/proxy.ts`。`next-auth` は beta を固定。YAML はマッピングでない文書も 400。開発サーバはエミュレータ無しの Firestore を拒否する。詳細はプラン本文。
