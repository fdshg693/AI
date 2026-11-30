# Step 2 の実装メモ

2026-11-26 にコードと `docs/SCHEMA.md` を読んで完了と判断した。移設作業の中でエミュレータテストは再実行していない。ローカル手順は `docs/INFRA.md` の `just test-firestore` / `just migrate-firestore`。

## 入っているもの

- `repo/firestore_repo.py`。`DATA_BACKEND=firestore` で `build_firestore_repo()`
- `migrate_to_firestore.py`（500 件バッチ、`--dry-run`、件数不一致で終了コード 1）
- `pyproject.toml` の `google-cloud-firestore>=2.16.0`
- `infra/firestore-emulator.compose.yml`（ポート 8085）
- `tests/test_repo_contract.py` が SQLite と Firestore の両方を契約として実行する

## 当初案との差

当初のフェーズ文書は、セッションと話題を auto-id にし、複合インデックスを Terraform で作る前提だった。実装は次のようになった。

- 単語のドキュメント ID は `{lang}__{word}`。既存単語は `context` だけ更新する。
- セッションと話題の ID は `counters/{name}` の整数。ドキュメント ID もその整数。移行は SQLite の整数 ID を保持し、カウンタを最大値に合わせる。
- フィルタとソートは Python 側。複合インデックスは定義していない。
- `created_at` は `SERVER_TIMESTAMP` で書き、読み出し時に UTC の `YYYY-MM-DD HH:MM:SS` へ変換する。
- クライアントは同期の `firestore.Client`。

この差は Step 4（インデックスを作らない）、Step 5（ID を振り直さない）、Step 6（語彙 ID と一覧の絞り方）の本文へ書いた。

## 本番

`DATA_BACKEND` の既定は `sqlite`。Cloud Run の env は `DB_PATH=/data/vocab.db` のまま。本番 Firestore への切替は Step 4 と 5。
