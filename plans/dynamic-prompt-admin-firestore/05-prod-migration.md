---
type: Plan Step
status: ready
---

# Step 5: 本番データ移行と切替

> [04-infra-firestore.md](04-infra-firestore.md) の後。本番の SQLite を Firestore に写し、MCP を `DATA_BACKEND=firestore` で動かす。不可逆に近い。

## やること

GCS 上の `/data/vocab.db` を別キーへ退避し、移行スクリプトで本番 Firestore に写す。件数一致のあと Cloud Run の `DATA_BACKEND` を `firestore` にする。旧ファイルは 1 週間以上残す。

## 読むべきファイル

**移行スクリプトの実引数（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/migrate_to_firestore.py` — `--source` / `--project` / `--dry-run` と、件数不一致の終了コード
- 読む: `mcps/dynamic_prompt/infra/terraform/storage.tf` — バケット名の組み立て（`project_id` 由来）。旧計画の固定バケット名は使わない
- 読む: `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — `DB_PATH` とボリューム。切替時に外す env と残すマウント

**エミュレータへ誤接続しないため（優先度: 高）**

- Grep: `FIRESTORE_EMULATOR_HOST` — 実行シェルに残っていないこと。残っていると本番に届かない

## 触るファイル

### 変更

- `mcps/dynamic_prompt/infra/terraform/cloud_run.tf` — env `DATA_BACKEND=firestore`。`DB_PATH` を外す。`/data` マウントと `FASTMCP_HOME` は残す
- `mcps/dynamic_prompt/docs/INFRA.md` — 永続化の説明を Firestore に更新する。バケットはプロンプトと FastMCP のホーム、および退避した SQLite 用、と書く

このステップでアプリケーションコードは変えない。SQLite 実装と `database.py` の削除は切替が安定してから（目安 1 週間後）のフォローで、本ステップの完了条件に含めない。

## 決定事項・注意点／落とし穴

| 決定                                                                                                                 | 理由                                                                                                        |
| -------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------- |
| 順番は「GCS へバックアップ」→「dry-run」→「本書き込み」→「件数と数件の目視」→「terraform apply」                     | 書き込み後に切替までの間も MCP は SQLite へ書き続ける。間隔を短くする。個人利用ではメンテナンス停止はしない |
| dry-run と本実行は退避したファイルを `--source` にする。稼働中のパスを直接読まない                                   | 読んでいる最中に WAL が進むのを避ける                                                                       |
| 移行スクリプトは SQLite の整数 ID をドキュメント ID として書き、`counters` をその最大値に合わせる。ID を振り直さない | Step 2 の実装。セッション ID が呼び出し側の整数のまま残る                                                   |
| 件数不一致（終了コード 1）のときは `DATA_BACKEND` を変えない                                                         | 空や一部だけの Firestore を本番が読み始めるのを防ぐ                                                         |
| 切替後に問題があれば `DATA_BACKEND` を外して再 apply し、退避した `vocab.db` を元のキーへ戻す                        | 切替後に Firestore へ入った新規分は SQLite に戻らない。異常は切替直後に見る                                 |
| 旧 `vocab.db`（と `-wal` / `-shm` があればそれも）はバケット内の `_archived/` へ移動し、1 週間残す                   | 即削除するとロールバックの元が消える                                                                        |
| フォローで SQLite 実装を消すときも `/data` マウントは残す判断を別に行う                                              | `FASTMCP_HOME=/data/.fastmcp` がマウントに依存している                                                      |

## 計画との差分

当初の移行案はセッションと話題を auto-id で新規採番する想定だった。実装は整数 ID を保持する。このステップの手順（バックアップ、dry-run、本書き込み、env 切替）は変わらない。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/INFRA.md`: 単一インスタンスの理由、永続化、移行とロールバックの手順を現状に合わせる。
- `mcps/dynamic_prompt/infra/AGENTS.md`: `max_instance_count = 1` を「SQLite の単一書き込み」のまま残さない。残すなら FastMCP のホームか運用上の理由を書き直す。
- `mcps/dynamic_prompt/src/dynamic_prompt/AGENTS.md`: フォローで shim を消したときに `database.py` の行を削る（本ステップでは削らない）。

## 進め方

- **実行主体**: メインのエージェントが手順を実行する。apply の前に dry-run の件数をユーザーへ見せる。
- **TODO化**: 「バックアップと dry-run」「本移行」「env 切替と INFRA.md」「退避移動」の 4 単位。env 切替だけがコードのコミットになる。
- **完了の確認**: Firestore の件数が SQLite と一致。Cloud Run が `DATA_BACKEND=firestore` で起動し、`get_words` / `save_words` / `send_quiz` / `get_quiz_results` / `get_past_topics` が本番データで動く。`/health` は 200。退避オブジェクトが GCS にある。
