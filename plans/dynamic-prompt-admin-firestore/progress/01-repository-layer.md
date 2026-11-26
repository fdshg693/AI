# Step 1 の実装メモ

2026-11-26 に、パッケージ内 `dynamic_prompt/plans/phase1-repository-layer.md` をこのプランへ移す際、コードを読んで完了と判断した。移設作業の中で pytest は再実行していない。

## 入っているもの

- `repo/base.py` の `VocabRepo` / `QuizRepo` / `TopicRepo` と `RepoBundle`
- `repo/sqlite_repo/`（`connection.py`、`schema.py`、`vocab.py`、`quiz.py`、`topic.py`）
- `repo/__init__.py` の `init_repo` / `get_repo`
- `tools.py`、`quiz_server.py`、`main.py` は `get_repo()` / `init_repo(DATA_BACKEND)` 経由
- `docs/SCHEMA.md` と `repo/AGENTS.md` にリポジトリ層の説明がある

## 当初案との差

- SQLite は 1 ファイルにまとめず、責務ごとにパッケージへ分割した。
- `database.py` は SQL を持たず、`sqlite_repo` の旧関数を re-export する。`get_repo()` への転送 shim ではない。
- `get_repo()` は未初期化のとき SQLite で `init_repo()` する。起動経路の `main.py` は `DATA_BACKEND` を渡す。
- 語彙の削除メソッドは Protocol に無い。状態変更は `process_answers` にまとまっている。

## 残しているもの

`database.py` の削除は Step 5 の切替が安定してから。本番は SQLite のままなので、このステップ単体のロールバックはコミット単位で足りる、という当初の判断は今も有効。
