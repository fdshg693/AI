---
type: Plan Step
status: ready
---

# Step 3: 管理 Web のパスワードとリンク

> [02-quiz-gate.md](02-quiz-gate.md) の管理 API と `docs/SCHEMA.md` の形を使う。本番デプロイ手順の追加は、管理 Web 本体の [07-admin-deploy.md](../dynamic-prompt-admin-firestore/07-admin-deploy.md) が済んだあとに、同じ Cloud Run へこの画面を載せる。

## やること

許可済みの管理画面から、固定パスワードの設定・更新・失効、クイズ一覧、リンクの再発行と個別失効ができるようにする。

## 読むべきファイル

**画面と保護（優先度: 高）**

- 読む: `mcps/dynamic_prompt/admin-web/src/app/(app)/layout.tsx` — ナビ。保護は `src/proxy.ts` がすでに掛けている
- 読む: `mcps/dynamic_prompt/admin-web/src/lib/mcp-client.ts` — reload と同じく、Bearer で MCP の管理 API を呼ぶ型
- 読む: `mcps/dynamic_prompt/admin-web/src/lib/firestore.ts` — 語彙は取得してから絞る。複合クエリを投げない
- 読む: `mcps/dynamic_prompt/admin-web/src/env.ts` — `MCP_SERVICE_URL` と `MCP_ADMIN_TOKEN`

**Step 2 の契約（優先度: 高）**

- 読む: Step 2 で更新した `mcps/dynamic_prompt/src/dynamic_prompt/admin_api.py` — 設定、失効、発行、状態取得のパスとステータス
- 読む: Step 2 で更新した `mcps/dynamic_prompt/docs/SCHEMA.md` — 一覧で読んでよいフィールド。ハッシュと生の一時キーは読まない

## 触るファイル

### 新規

- `mcps/dynamic_prompt/admin-web/src/app/(app)/quizzes/page.tsx` — 状態、パスワードフォーム、クイズ一覧
- `mcps/dynamic_prompt/admin-web/src/app/api/quiz-gate/` — 管理 API へのプロキシ。ブラウザへ MCP トークンを渡さない
- `mcps/dynamic_prompt/admin-web/src/lib/quiz-gate.ts` — 一覧は Firestore を直接読む。書き込みは MCP だけ
- 対応する単体テスト（既存の `src/lib/*.test.ts` の置き方に合わせる）

### 変更

- `mcps/dynamic_prompt/admin-web/src/app/(app)/layout.tsx` — 「クイズ」へのリンク
- `mcps/dynamic_prompt/admin-web/README.md`、`admin-web/AGENTS.md`
- `mcps/dynamic_prompt/AGENTS.md` — 管理画面でクイズ入口を操作する、の 1 行
- `mcps/dynamic_prompt/docs/INFRA.md` — 本番でゲートをオンにする操作順（画面でパスワードを設定する）

## 決定事項・注意点／落とし穴

| 決定                                                                                                           | 理由                                                                                                                                                             |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 書き込みは Step 2 の管理 API だけ。画面は Firestore のハッシュを直接書かない                                   | scrypt を Node に複製しない。平文は管理 API までの HTTPS と Bearer にだけ載る                                                                                    |
| 一覧は Firestore を直接読む。`where` を重ねない                                                                | 語彙画面と同じ。複合インデックスを再開しない。規模は個人利用のまま                                                                                               |
| 画面に出すのは、未設定 / 設定済み / 失効、世代、最終更新、タイトル、言語、スラッグ、一時キーの期限と失効の有無 | パスワードは保存後に再表示しない。生の一時キーは発行レスポンスの一度だけ                                                                                         |
| 「リンクをコピー」は発行 API の戻り URL をその場で見せる。一覧の行にはスラッグまで                             | 生キーを永続化すると期限が形だけになる                                                                                                                           |
| パスワードの更新も失効も世代を上げる。1 本のリンクの失効は別ボタンで、そのスラッグの一時キーを止める           | 更新で世代を上げないと古いクッキーが残る。リンク失効はパスワードを変えず、そのスラッグのデータを止める（Step 2。生きているキーが残っているスラッグは開き直せる） |
| ローカル確認はエミュレータと、同じ `MCP_ADMIN_TOKEN` のローカル MCP。本番 Firestore には書かない               | [admin-web/README.md](../../mcps/dynamic_prompt/admin-web/README.md) の現行                                                                                      |
| URL の組み立ては MCP 側（`SERVICE_URL`）に任せる                                                               | 管理画面が一時キーと基底 URL を別々に持たない                                                                                                                    |

未設定のときは、公開 HTTP がまだ無認証であることを画面に書く。設定済みに変えたあとで、Step 1 のスラッグ URL がパスワードを要求するようになる。

## ルール更新ポイント

- `mcps/dynamic_prompt/admin-web/AGENTS.md`: `/quizzes` と、書き込みが管理 API であること。
- `mcps/dynamic_prompt/admin-web/README.md`: ローカルでパスワードを設定し、失効するとクッキーが切れる、までの確認手順。
- `mcps/dynamic_prompt/AGENTS.md`: 管理 Web の地図にクイズ入口を 1 行足す。詳細は README に置く。
- `mcps/dynamic_prompt/docs/INFRA.md`: 本番でゲートを使う前に、デプロイ済みの管理画面からパスワードを設定する、という順序。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「状態取得とパスワードの設定・失効」「一覧とリンクの発行・個別失効」の 2 コミット。
- **完了の確認**: 許可メールで `/quizzes` が開く。パスワード設定後、Step 2 の URL がパスワードを要求する。失効後、古いクッキーでは問題 JSON が取れない。発行した URL は一度だけ表示され、一覧を再読込しても生のキーは出ない。許可外と未ログインは既存の保護のまま。本番の Cloud Run と本番 Firestore は触らない。
