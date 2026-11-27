---
type: Plan Step
status: implementing-done
---

# Step 1: スラッグ付き URL

> 認証は [02-quiz-gate.md](02-quiz-gate.md)。このステップだけでは本番に出さない（概要の決定事項）。

## やること

各クイズに推測不能なスラッグを付け、`/q/{slug}` でその 1 件を DB から開く。`send_quiz` と `send_free_quiz` はフル URL を返す。

## 読むべきファイル

**配送が 1 本に潰れている箇所（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py` — 単一の `asyncio.Queue`、`/`、`/api/pending`、`push_quiz`
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — HTTP モードがクイズルートを個別に並べ、`Mount("/")` より前に置くこと
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/tools.py` の `send_quiz` と `send_free_quiz` — HTTP では「サービスのルート」とだけ返している

**保存形と契約テスト（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/base.py` の `QuizRepo`
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/schema.py` — `_MIGRATIONS` の次番号
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/quiz.py` と `repo/firestore_repo.py` の `create_session` / `get_pending`
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_repo_contract.py` — 両バックエンドの契約

**ブラウザが正答をいつ使うか（優先度: 中）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/static/quiz.js` — 起動時の `/api/pending` と `/events`、提出後の結果表示
- Grep: `correct_index` — `static/quiz.js` と `quiz_server.py`。提出前のペイロードに含めている箇所

## 触るファイル

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_quiz_slug.py` — スラッグで 1 件取れ、別スラッグと混ざらないこと

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/base.py` — スラッグ指定の取得を `QuizRepo` に足す
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/schema.py`、`quiz.py` — 列の追加と、既存行への埋め戻し
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/firestore_repo.py` — セッション文書にスラッグ。文書 ID は整数のまま。スラッグの無い既存文書へ埋める
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/__init__.py` — Firestore 初期化のときに、欠けているスラッグを埋める処理を呼ぶ
- `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py` — `/q/{slug}` と、その 1 件を返す API。ハンドラはここに置く
- `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — HTTP のルート表へ同じハンドラを足す（`Mount("/")` より前）
- `mcps/dynamic_prompt/src/dynamic_prompt/tools.py` — 両送信ツールの戻り値をフル URL にする。SSE に積む問題文からは正答を外す
- `mcps/dynamic_prompt/src/dynamic_prompt/static/quiz.js`、`quiz.html` — `/q/{slug}` はそのスラッグの API だけを読む。`/events` と `/api/pending` はルート `/` だけが使う
- `mcps/dynamic_prompt/docs/SCHEMA.md`、`docs/ARCHITECTURE.md`、`TOOLS.md`、`README.md`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/test_repo_contract.py` — スラッグ取得を契約に足す

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                               | 理由                                                                                                                                                                                              |
| -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| スラッグは URL-safe な 128bit 乱数。セッション ID とは別フィールド                                                                                                                                 | 列挙を避け、既存の整数 ID とカウンタを変えない                                                                                                                                                    |
| Firestore の文書 ID は `str(session_id)` のまま。取得はスラッグの単一フィールド等価                                                                                                                | 複合インデックスを足さない、という [SCHEMA.md](../../mcps/dynamic_prompt/docs/SCHEMA.md) の現行に合わせる。単一フィールドの等価は自動インデックスで足りる                                         |
| 既存セッションにもスラッグを埋める。SQLite は `_MIGRATIONS`。Firestore は初期化時に、スラッグの無い文書へだけ書く                                                                                  | 本番の正本は Firestore で、移行スクリプトの再実行は既存データを上書きする。`migrate_to_firestore.py` は触らない                                                                                   |
| スラッグ画面は `/api/quizzes/{slug}` だけを読む。`/events` と `/api/pending` には繋がない                                                                                                          | `/events` は単一キューを `get()` で消費する。スラッグ画面が繋ぐとタブ同士でイベントを取り合い、URL と表示がずれる。同じ静的ファイルでもパスで分岐する                                             |
| 提出前にブラウザへ出す JSON と SSE から `correct_index` と `model_answer` を外す。リポジトリの採点用の値と、MCP ツールが見る模範解答は残す。ブラウザへの提出レスポンスからも `model_answer` を外す | 正答のハイライトは提出レスポンスの `correct_index` で足りる。`send_free_quiz` の push は既に模範解答を外している。選択式の `push_quiz` はシャッフル後の問題をそのまま積んでいるので、ここを変える |
| スラッグページは DB を読む。グローバルキューは stdio の `/` 用に残す                                                                                                                               | 複数 URL の本体は取得です。キューの分配をこのステップで作り替えない                                                                                                                               |
| URL の基底は、HTTP なら `SERVICE_URL`、stdio なら起動中ポートの `http://127.0.0.1:{port}`                                                                                                          | OAuth が既に `SERVICE_URL` を公開基底に使っている。一時キーはこのステップでは付けない                                                                                                             |
| `get_pending` は「最新の未回答 1 件」のまま                                                                                                                                                        | ルート画面の互換。複数件の入口はスラッグ側にだけ足す                                                                                                                                              |

stdio の `quiz_server.py` と HTTP の `main.py` はルート表が別です。ハンドラを片側だけに足すと、もう一方の起動で URL が 404 になります。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/SCHEMA.md`: `quiz_sessions` にスラッグ。Firestore も同じフィールド。
- `mcps/dynamic_prompt/docs/ARCHITECTURE.md`: `/q/{slug}` と、提出前ペイロードから正答を外すこと。キューはルート画面用のまま、と書く。
- `mcps/dynamic_prompt/TOOLS.md` と `README.md`: 送信ツールがフル URL を返すこと。パス一覧に `/q/{slug}` を足す。
- `mcps/dynamic_prompt/src/dynamic_prompt/static/AGENTS.md`: スラッグページでも同じ静的ファイルを使う、の 1 行。

## 実行中に判明した変更

クイズルートは `quiz_server.quiz_routes()` に集約し、stdio のアプリと HTTP の `main.py` が同じリストを展開する。`create_session` は省略可能な `slug` を受け、送信ツールはその値でフル URL を組む。詳細は [progress/01-slug-urls.md](progress/01-slug-urls.md)。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「両バックエンドのスラッグと契約テスト」「ルート、静的 UI、ツールの URL」の 2 コミット。
- **完了の確認**: 続けて 2 件送ると URL が異なり、それぞれがその問題だけを表示する。提出前の JSON に正答と模範解答が無い。stdio の `/` は今までどおり最新 1 件を表示する。
