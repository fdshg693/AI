---
type: Plan Step
status: ready
---

# Step 1: リポジトリ層

## やること

データアクセスを Protocol で隠し、ツール・クイズ UI・起動はリポジトリ経由にする。SQLite の挙動と戻り値の形は変えない。

## 読むべきファイル

**今の SQL と呼び出しを把握するため（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/database.py` — 移す関数と戻り値の正本
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/tools.py` — `database.*` の呼び出し箇所
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/quiz_server.py` — 同上
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — 起動時の `init_db()`

**テストがどの API を import しているか（優先度: 中）**

- Grep: `from dynamic_prompt.database` と `database.` — `src/dynamic_prompt/tests/` 配下。シグネチャを変えるとここが落ちる

## 触るファイル

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/base.py` — `VocabRepo` / `QuizRepo` / `TopicRepo` と `RepoBundle`
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo.py` — 既存 `database.py` の移設。`build_sqlite_repo()`
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/__init__.py` — `init_repo()` / `get_repo()`。このステップの backend は `sqlite` のみ

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/database.py` — 旧 API 名を残す薄い shim。中身の SQL は持たない。削除は 05 の後
- `mcps/dynamic_prompt/src/dynamic_prompt/tools.py`、`quiz_server.py` — `get_repo()` 経由に置換
- `mcps/dynamic_prompt/src/dynamic_prompt/main.py` — `init_repo(DATA_BACKEND)`。未設定時は `sqlite`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/conftest.py` — 一時 DB の仕掛けは維持し、`init_repo("sqlite")` を呼ぶ
- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md`、`repo/AGENTS.md`、`docs/SCHEMA.md`

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| --- | --- |
| Protocol のシグネチャは現行 `database.py` の戻り値に合わせる。このステップで引数や戻り値の形を変えない | 後続の Firestore 実装が同じ契約を守れるようにする。名前の整理は実装時に既存呼び出しへ合わせ、呼び出し側の振る舞いを変えない |
| `get_repo()` は未初期化なら例外にする。起動時に `init_repo` を必ず呼ぶ | 暗黙の SQLite 初期化があると、Firestore モードで取り違える |
| `database.py` は残す | 既存テストの import を一度に壊さない。SQL の正本は sqlite 実装側に移す |
| 本番のデータファイルと Cloud Run の設定はこのステップで触らない | ローカルの構造変更だけ。ロールバックはコミット単位 |

## ルール更新ポイント

- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md`: `database.py` は互換 shim、新規コードは `get_repo()`、と書く。
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/AGENTS.md`: Protocol と SQLite 実装の地図を新設する。
- `mcps/dynamic_prompt/docs/SCHEMA.md`: 呼び出しが `get_repo()` 経由になったことと、テーブル定義の置き場所を書く。

## 進め方

- **実行主体**: メインのエージェントがインタフェース、移設、呼び出し置換まで通す。
- **TODO化**: 「Protocol と SQLite 移設」「呼び出し側と shim」「テストと AGENTS / SCHEMA」の 3 コミット。
- **完了の確認**: アンブレラのルートで `uv run --package dynamic_prompt pytest mcps/dynamic_prompt/src/dynamic_prompt/tests/ -v` が緑。stdio と `TRANSPORT=http` の両方で起動し、`get_words` / `save_words` / `send_quiz` がこれまでどおり動く。`tools.py` / `quiz_server.py` / `main.py` から `database.` の直接呼び出しが無い。
