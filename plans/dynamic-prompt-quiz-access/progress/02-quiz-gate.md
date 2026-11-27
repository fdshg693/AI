# Step 2 実装メモ

## 実装メモ

- 資格情報は 1 行（SQLite `quiz_gate_credential`、Firestore `quiz_gate/credential`）。一時キーは別テーブル / コレクション `quiz_temp_keys`。どちらも平文を置かない。時刻は UTC の `YYYY-MM-DD HH:MM:SS` 文字列。
- パスワードは scrypt（N=2^14, r=8, p=1）。一時キーは 256bit の `token_urlsafe` で、保存は SHA-256。照合は `hmac.compare_digest`。
- 定数は `TEMP_KEY_TTL` 24 時間、`COOKIE_TTL` 12 時間、ロックは 5 回で 1 分、10 回で 15 分、20 回で 1 時間。プロンプト YAML には置いていない。
- 失敗回数の加算は SQLite `BEGIN IMMEDIATE` と Firestore トランザクション。ロック中の追加失敗は回数を増やさない。
- 管理 API は既存の Bearer。`GET /admin/api/quiz-gate`、`POST .../password`、`POST .../revoke`、`POST .../links`、`POST .../links/revoke`。生の一時キーは発行レスポンスの `url` だけ。
- 照合成功は 303 で `/q/{slug}` へ戻り、`Set-Cookie` は httpOnly / `SameSite=Lax` / `Path=/`。`Secure` は `X-Forwarded-Proto: https` か URL スキームが https のときだけ。
- ゲート中の送信は `POST /api/quizzes/{slug}/submit`。再発行ツールは `reissue_quiz_link`。問題は複製しない。
- テストがゲートを SQLite で通すとき、`TRANSPORT=http` と `DATA_BACKEND=firestore` を環境変数に置き、初期化済みの SQLite リポジトリを使う。プロセスは Firestore に接続しない。

## 完了記録

- 完了範囲: 両バックエンドの資格情報・一時キー・失敗回数、`quiz_gate.py`、管理 API、ゲート中のスラッグ API とパスワード欄、送信ツールの一時キー付き URL、`reissue_quiz_link`、`QUIZ_COOKIE_SECRET` の見本と Terraform、SCHEMA / ARCHITECTURE / INFRA / TOOLS / README / AGENTS。
- 検証: アンブレラのルートで `uv run --package dynamic_prompt pytest mcps/dynamic_prompt/src/dynamic_prompt/tests/ -q` が 199 passed。キーの無い URL の 404、正しいパスワードでの 303 とクッキー、リダイレクト先にキーが残らないこと、スラッグ API だけが通り `/api/pending` が空であること、一時キー全失効でデータが止まること、パスワード更新で古いクッキーが拒否されること、失敗が別接続から読めること、stdio の URL にキーが無いことを `test_quiz_gate.py` で確認した。ブラウザでパスワード欄をクリックする確認はしていない。Firestore エミュレータは起動していない。契約テストの Firestore 側はスキップのまま、保存の形は SQLite と同じ Protocol に足した。
- 計画との差分: 期限とロックの数値は上記の定数。進め方の 3 コミットは、テストと文書がゲート全体にまたがるため 1 コミットにした。挙動は決定事項どおり。
