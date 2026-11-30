# Step 5 の実装メモ

## 退避と件数

`FIRESTORE_EMULATOR_HOST` は未設定。本番バケットの `vocab.db` / `-wal` / `-shm` を `_backup/vocab-20261126-194659/` へコピーしてから、ローカルの整合スナップショットを `--source` にした。`-wal` は 0 バイト。`PRAGMA integrity_check` は `ok`。

dry-run と本書き込みの件数は同じ。

| テーブル       | SQLite | Firestore |
| -------------- | -----: | --------: |
| unknown_words  |      0 |         0 |
| quiz_sessions  |      0 |         0 |
| quiz_questions |      0 |         0 |
| story_topics   |      1 |         1 |

話題ドキュメント ID は `1`、言語は `fr`、本文長 23、要約長 139、`created_at` は `2026-11-17 10:43:34`。カウンタは `quiz_sessions=0`、`story_topics=1`。移行スクリプトは終了コード 0。

## 切替

`cloud_run.tf` に `DATA_BACKEND=firestore` を足し、`DB_PATH` を外した。`/data` と `FASTMCP_HOME` は残した。`max_instance_count = 1` のコメントは GCS 上の `FASTMCP_HOME` に書き換えた。

`terraform plan` は in-place 更新 1 件。env は 1 ブロック減、1 ブロック増（他は unchanged）。同時に、Step 4 で残していた `client` / `client_version` とサービス直下 `scaling` の差分も消える。追加 0、削除 0。保存した plan を apply した。

稼働リビジョンは `dynamic-prompt-00004-l99`（トラフィック 100%）。env は `DATA_BACKEND=firestore`。`DB_PATH` は無い。`GET /health` は 200。`GET /api/pending` は 200 `{}`。

イメージの `ENV DB_PATH` は変えていない。Cloud Run が `DATA_BACKEND` を渡すので、プロセスは SQLite を開かない。

## ツール確認

本番 Firestore に対して、ツールが使うリポジトリメソッドと、認証不要のクイズ HTTP を組み合わせた。確認用に単語 `zzstep5probe` とセッション 1 を書き、読み戻したあと削除し、`quiz_sessions` カウンタを 0 に戻した。

- `get_past_topics`: 話題 id 1（長さは移行元と一致）
- `save_words`: Cloud Run `POST /api/save_words` が 200。直後の復習プールにその単語だけが出た
- `get_words`: 本番データは 0 件。プローブ保存後に 1 件、削除後に 0 件
- `send_quiz`: `create_session` がセッション 1。Cloud Run `GET /api/pending` が同じセッションを返した
- `get_quiz_results`: Cloud Run `POST /api/submit` のあと、完了済み 1 件（1/1）。削除後のセッション件数は 0

削除後の件数は語彙 0、セッション 0、質問 0、話題 1。`GET /api/pending` は再び `{}`。

## 退避移動

切替とヘルス確認のあと、バケット直下の `vocab.db` / `-wal` / `-shm` を `_archived/vocab.db-20261126`（`-wal` / `-shm` も日付付き）へ移動した。直下に `vocab.db*` は残っていない。`_backup/vocab-20261126-194659/` も残している。移動後の `GET /health` は 200。

## 完了記録

Step 5 の範囲（GCS 退避、件数一致の移行、`DATA_BACKEND=firestore`、旧ファイルの `_archived/` 移動、INFRA と AGENTS の更新）を完了した。検証は上記。計画との差分は、イメージの `DB_PATH` を残したこと、`infra/terraform/AGENTS.md` も更新したこと、apply が既知の Cloud Run メタデータ差分を同時に消したこと。SQLite 実装の削除は本ステップに含めない。
