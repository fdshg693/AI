# Step 1 実装メモ

## 実装メモ

- スラッグは `secrets.token_urlsafe(16)`（128bit、URL-safe）。`create_session(..., slug=None)` が省略時に生成する。送信ツールは自分で生成した値を渡し、同じ文字列でフル URL を返す。
- SQLite はマイグレーション 4 が列追加、既存行の埋め戻し、一意インデックス `idx_quiz_sessions_slug` まで行う。`SqliteQuizRepo.backfill_missing_slugs` は 0 を返す。
- Firestore の文書 ID は `str(session_id)` のまま。取得は `slug` の単一フィールド等価。初期化時にスラッグの無い文書へだけ `update` する。`migrate_to_firestore.py` は変更していない。
- 提出前のブラウザ JSON と SSE からは `correct_index` と `model_answer` を外す。提出レスポンスは `model_answer` だけ外し、`correct_index` はハイライト用に残す。リポジトリの戻り値は採点用の値を残す。
- `/` はこれまでどおり `/api/pending`（最新の未回答 1 件）と `/events`。`/q/{slug}` は同じ `quiz.html` / `quiz.js` で、`/api/quizzes/{slug}` だけを読む。

## 完了記録

- 完了範囲: 両バックエンドのスラッグ保存と取得、`/q/{slug}` と `/api/quizzes/{slug}`、送信ツールのフル URL、提出前ペイロードから正答と模範解答を外すこと、SCHEMA / ARCHITECTURE / TOOLS / README / static の AGENTS。
- 検証: アンブレラのルートで `uv run --package dynamic_prompt pytest mcps/dynamic_prompt/src/dynamic_prompt/tests/ -q` が 173 passed。スラッグの分離、ルートが最新 1 件であること、提出前 JSON に正答と模範解答が無いこと、stdio 相当の URL と `SERVICE_URL` の URL は `test_quiz_slug.py` と契約テストで確認した。ブラウザで画面をクリックする確認はしていない。
- 計画との差分: ルート表を `quiz_routes()` に集約した（stdio と HTTP の片方だけ 404 になる落とし穴への実装）。`create_session` に省略可能な `slug` 引数を足した。挙動はプランの決定事項どおり。
