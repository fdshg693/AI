---
type: Plan Step
status: implementing-done
---

# Step 2: Firestore 実装と移行スクリプト

> [01-repository-layer.md](01-repository-layer.md) の後。ローカルのエミュレータまで。本番の切替は [05-prod-migration.md](05-prod-migration.md)。

## やること

`DATA_BACKEND=firestore` で Step 1 と同じ契約のリポジトリが動くようにする。SQLite から Firestore へ写すスクリプトを足し、エミュレータで契約テストと dry-run が通るところまで行う。既定の起動は SQLite のまま。

## 読むべきファイル

**契約を崩さないため（優先度: 高）**

- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/base.py` — 実装すべきメソッドと戻り値
- 読む: `mcps/dynamic_prompt/src/dynamic_prompt/repo/sqlite_repo/` — ステータス遷移、クイズの採点、時刻の文字列形式の正本

**依存の足し方（優先度: 中）**

- 読む: `mcps/dynamic_prompt/pyproject.toml` — 依存の置き場所。アンブレラの workspace メンバーになっていること
- 読む: `mcps/dynamic_prompt/docs/SCHEMA.md` — テーブルとステータス値

## 触るファイル

### 新規

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/firestore_repo.py` — `FirestoreVocabRepo` / `FirestoreQuizRepo` / `FirestoreTopicRepo`
- `mcps/dynamic_prompt/src/dynamic_prompt/migrate_to_firestore.py` — `--source` / `--project` / `--dry-run`
- `mcps/dynamic_prompt/infra/firestore-emulator.compose.yml` — ポート 8085。ホストに JDK を要求しない

### 変更

- `mcps/dynamic_prompt/src/dynamic_prompt/repo/__init__.py` — `backend == "firestore"` で `build_firestore_repo()`。プロジェクトは `GOOGLE_CLOUD_PROJECT`
- `mcps/dynamic_prompt/pyproject.toml` — `google-cloud-firestore>=2.16.0`
- `mcps/dynamic_prompt/src/dynamic_prompt/tests/conftest.py` と契約テスト — 既定は sqlite。`FIRESTORE_EMULATOR_HOST` が無い Firestore テストは skip
- `mcps/dynamic_prompt/docs/SCHEMA.md`、`docs/INFRA.md`、`repo/AGENTS.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                      | 理由                                                                                               |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| クライアントは同期の `firestore.Client`。`AsyncClient` は使わない                                                                                                         | 既存のツールとクイズサーバーが同期                                                                 |
| 単語ドキュメント ID は `lang` と `word` の自然キーで upsert。`created_at` は新規のときだけ書く                                                                            | 同じ単語の再保存で作成時刻を潰さない                                                               |
| セッションと話題の ID は `counters/{name}` をトランザクションで進めた整数。ドキュメント ID もその整数。質問のサブコレクション ID は 0 始まりのインデックス                | 呼び出し側の `session_id` が整数のまま。auto-id の文字列にすると契約が壊れる                       |
| `get_review_pool` は `unlearned`/`wrong` と、期限を過ぎた `memory_test` を別クエリで取り、Python でマージしてからサンプルする                                             | Firestore の OR 制約。個人規模なら全件取得で足りる                                                 |
| `created_at` の書き込みは `SERVER_TIMESTAMP`。読み出しは UTC の `YYYY-MM-DD HH:MM:SS` 文字列に戻す。絞り込みとソートは複合インデックスを避け、取得後に Python で行う      | SQLite の `datetime('now')` に近い形を返す。個人規模なので全候補を取ってサンプルして足りる         |
| 移行は 500 件バッチ。ドキュメント ID は SQLite の整数 ID を保持し、カウンタを最大値に合わせる。`--dry-run` は書き込まず件数だけ出す。書き込み後に件数が違えば終了コード 1 | 05 で本番にそのまま使う。ID を振り直すと既存のセッション参照が合わない                             |
| エミュレータは `FIRESTORE_EMULATOR_HOST=127.0.0.1:8085`。SDK がこの変数で接続先を切り替える                                                                               | 本番プロジェクトに誤って書かないための条件。dry-run 以外でも、この変数が残っていると本番に届かない |

コレクションは `unknown_words`、`quiz_sessions`（サブコレクション `questions`）、`story_topics`。フィールドは [SCHEMA.md](../../mcps/dynamic_prompt/docs/SCHEMA.md) のテーブルに対応させる（`question_type` は `mc` / `free`、自由回答は `model_answer` と `user_answer_text`）。

## 実行中に判明した変更

- 当初の auto-id と複合インデックスは採用しなかった。04 は `firestore_indexes.tf` を作らない。05 の移行は整数 ID を保持する、と各ステップへ書いた。
- 契約テストは `tests/test_repo_contract.py`。エミュレータは `infra/firestore-emulator.compose.yml`（パッケージルートで `task local:firestore:up` / `task local:firestore:test`）。
- 詳細 → [progress/02-firestore-impl.md](progress/02-firestore-impl.md)

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/SCHEMA.md`: Firestore のドキュメント形、ID の振り方、移行コマンドを書く。
- `mcps/dynamic_prompt/docs/INFRA.md` と `infra/AGENTS.md`: エミュレータの起動（compose または `task local:firestore:up`）と契約テストのコマンドを書く。
- `mcps/dynamic_prompt/src/dynamic_prompt/repo/AGENTS.md`: `firestore_repo.py` と `DATA_BACKEND` を地図に足す。

## 進め方

- **実行主体**: メインのエージェント。エミュレータが要る確認はローカルで行う。
- **TODO化**: 「依存と Firestore 実装」「ファクトリと契約テスト」「移行スクリプトとエミュレータ定義」の 3 コミット。
- **完了の確認**: エミュレータ起動下で契約テストが緑。`DATA_BACKEND=firestore` で起動し、`get_words` / `save_words` / `send_quiz` / `get_quiz_results` / `save_story_topic` / `get_past_topics` がエミュレータに対して動く。dry-run が SQLite と Firestore の件数差を出す。`DATA_BACKEND` 未設定の起動は SQLite のまま。
