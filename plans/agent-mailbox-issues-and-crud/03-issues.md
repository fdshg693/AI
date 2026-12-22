---
type: Plan Step
status: implementing-done
---

# Step 3: イシュー（依頼スレッドを束ねる）のデータ・API・CLI

## やること

- イシューを足す。項目は `id`（UUID、呼び出す側が作る）・`title`・`body`・`preview`（索引は `body` を射影しないので一覧用）・`status`（`open`/`closed`）・`sender`・`version`・`member_count`・作成・更新日時。
- 依頼はイシューに 0 か 1 つ属する。依頼の作成時（`POST /requests` の `issue_id`）か、後からの付け替えで紐づける。
- API（UI・端末の両方。端末は `session` 付き）:
  - `GET /issues?status=&limit=&cursor=`・`POST /issues`
  - `GET /issues/{id}`（イシューと、属する依頼の一覧）
  - `PATCH /issues/{id}`（`version` と `title`・`body`・`status`）
  - `DELETE /issues/{id}`（UI だけ。依頼は消さず、紐づけを外す）
  - `POST /requests/{id}/issue`（`issue_id`。`null` で外す。`just dev` が PUT を受けないので POST にする）
- 依頼の詳細・一覧の応答に `issue_id` を足す（名前は含めない。名前が要る画面・CLI は `GET /issues/{id}` を別に読む）。
- CLI: `issue create --title ... --file ...`・`issue list`・`issue show <ID>`・`issue edit <ID> ...`・`issue close <ID>`・`issue link <依頼ID> <イシューID>`・`issue unlink <依頼ID>`、`send --issue <ID>`。`show` の見出しに属するイシューを出す。

## 読むべきファイル・実行推奨Grep

**データの置き方（優先度: 高）**

- 読む: `infra/agent-mailbox/lambda/store.py` 冒頭の表と `_meta_item`・`by_status`（`status#` の接頭辞が固定。イシューの一覧用に接頭辞を引数にする）・`get_requests`・`commit`・`sync_expiry`
- 読む: `infra/agent-mailbox/terraform/main.tf` の `lookup` 索引の `non_key_attributes` — イシューの一覧に使う項目（`id`・`title`・`preview`・`status`・`version`・`created_at`・`updated_at`・`sender`）が射影済みで、索引を作り直さずに済むことを確かめる
- 読む: `infra/agent-mailbox/AGENTS.md`「壊してはいけないこと」の索引の項

**API の形（優先度: 中）**

- 読む: `infra/agent-mailbox/lambda/handler.py` — `ROUTES`・`_list`・`_create`・`Call`
- 読む: `infra/agent-mailbox/lambda/mailbox.py` — `create`（ID の再送と `id_conflict`）、`listing`（`not_before` を本体から読み足す箇所）
- 読む: `infra/agent-mailbox/tests/helpers.py` — `Api`・`Device`（テストの書き方）

**CLI（優先度: 中）**

- 読む: `tools/agent-mailbox/agent_mailbox/cli.py` — サブコマンドの足し方（`add`）、`cmd_list`・`cmd_show`・`cmd_send`
- 読む: `tools/agent-mailbox/agent_mailbox/render.py` — 一覧・スレッドの出し方、`<mailbox-text>` の囲み

## 触るファイル

### 新規

- `infra/agent-mailbox/lambda/issues.py` — イシューの作成・一覧・詳細・編集・削除・付け替え
- `infra/agent-mailbox/tests/test_issues.py`

### 変更

- `infra/agent-mailbox/lambda/store.py` — イシューの項目（`pk = issue#<id>`、`sk = meta` と `request#<依頼ID>`）、付け替えのトランザクション、一覧（索引の `index_pk = issue#<status>`、`by_status` の汎用化）、`sync_expiry` が紐づけの項目にも依頼の `expires_at` を写す。冒頭の表を更新
- `infra/agent-mailbox/lambda/mailbox.py` — `create` の `issue_id`、`_SUMMARY` に `issue_id`、`listing` で本体から `issue_id` を読み足す、`delete` でイシュー側の紐づけも消す
- `infra/agent-mailbox/lambda/handler.py` — 経路を `device`・`ui` に足す
- `infra/agent-mailbox/lambda/validate.py` — `issue_id`・イシューの `status`
- `infra/agent-mailbox/tests/helpers.py`・`test_mailbox.py`
- `infra/agent-mailbox/scripts/dev_server.py` — 見本のイシューを 1 件入れる（経路は POST・PATCH・DELETE・GET だけなので PUT 対応は要らない）
- `tools/agent-mailbox/agent_mailbox/cli.py`・`render.py`、`tools/agent-mailbox/tests/`
- `tools/agent-mailbox/README.md`

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                                                                                                                                                                                                 | 理由                                                                                                              |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------- |
| イシュー側の紐づけの項目と依頼の `issue_id` は、`store.commit` を拡張した 1 トランザクションで同時に書く（依頼の `revision` 条件・イシューの存在の `ConditionCheck`・旧イシューの紐づけの削除・新イシューの紐づけの追加）                                                                  | 片方だけ書かれると一覧と詳細が食い違う。AGENTS.md の「書き込みはすべて `store.commit`」に従う                     |
| 一覧は `lookup` 索引に `index_pk = issue#<status>` で載せる。`issue_id` は索引に射影しない                                                                                                                                                                                                 | 射影の残り枠を使わない。依頼の一覧の `issue_id` は `not_before` と同じく本体から読み足す                          |
| イシューの `status` は依頼の状態に連動させない                                                                                                                                                                                                                                             | 束ねる見出しで、閉じるかどうかは人が決める                                                                        |
| イシューの詳細は紐づけの項目を読み、`get_requests` で生きている依頼だけを返す                                                                                                                                                                                                              | 依頼の TTL 削除はイシューのパーティションに届かない。読むときに除外する                                           |
| イシューの削除は、メタを先に消してから各依頼の `issue_id` を外す                                                                                                                                                                                                                           | メタが無ければ新しい紐づけが `ConditionCheck` で失敗し、掃除の後ろから足されない（`delete_request` と同じ考え方） |
| 依頼の削除（`DELETE /requests/{id}`）はイシュー側の紐づけも消す                                                                                                                                                                                                                            | 残っても読むときに除外されるが、件数の上限に数えられるため                                                        |
| 1 イシューの依頼は 200 件まで（`thread_full` と同じ考え方で 409）。件数はイシューのメタの `member_count` に持ち、付け替えのトランザクションでメタを条件付き `Update`（`attribute_exists(pk) AND member_count < :max`。存在の確認も兼ね、同じ項目に `ConditionCheck` を重ねない）で増減する | `ConditionCheck` では数えられない。詳細の応答を Lambda の上限内に保つ                                             |
| イシューのメタの編集（`PATCH /issues`）は `version` を条件にした、変える項目だけの `Update` にし、`member_count` を上書きしない                                                                                                                                                            | 付け替えと編集が同時に走ると件数が壊れる                                                                          |
| 紐づけの項目には依頼の `expires_at` を写す（`sync_expiry` をイシュー側の項目にも広げる）。上限に達したときは、生きている依頼を数え直して `member_count` を直してから判定する                                                                                                               | 依頼が TTL で消えても紐づけと件数が残り、上限に誤って達するのを防ぐ                                               |
| 端末もイシューを作る・付け替えられる。削除だけは UI                                                                                                                                                                                                                                        | 要望の「Claude は自由に」。削除は束ねを丸ごと失うので人の操作にする                                               |
| 閉じたイシューにも紐づけられる                                                                                                                                                                                                                                                             | 閉じた後に関連の依頼が見つかることがある。状態は見出しの印にすぎない                                              |
| 依頼の `issue_id` が消えたイシューを指していても許す（詳細・CLI は「削除済みのイシュー」と出す）                                                                                                                                                                                           | イシューの削除の掃除が途中で止まると残りうる                                                                      |
| 古いサーバーは `issue_id` を黙って無視するので、CLI は応答の `issue_id` が送った値と違えば警告する                                                                                                                                                                                         | Step1 の `scope` と同じ考え方（`warn_ignored`）                                                                   |
| 付け替えも依頼の `version` を上げる                                                                                                                                                                                                                                                        | 一覧の更新順に出る。UI の編集と同じ楽観ロックが使える                                                             |

- 付け替えの再送: 同じ `issue_id` への付け替えは、既に付いていれば成功として返す（ID を持たない操作なので冪等にする）。
- イシューの `sender` は依頼と同じ `actor.party()`。
- `POST /requests` の `issue_id` は作成と同じトランザクションで紐づけの項目も書く。`create_request` を `commit` 相当のトランザクションに変える必要がある点に注意（今は単独の `put_item`）。失敗の理由は見分けず、読み直して判断し直す（依頼があれば ID の再送、イシューが無ければ 404、上限なら 409 `issue_full`）。`issue_id` が無いときは今の `put_item` のままでよい。

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md` に「イシュー」節を足す: パーティションの形、付け替えは 1 トランザクション、TTL は依頼側だけで読むときに除外、削除の順序
- `tools/agent-mailbox/cli.py` の `AI_HELP_NOTES`: `issue` コマンドと `send --issue`

## 進め方

- **実行主体**: サーバーはメインのエージェント。CLI は API が固まった後、サブエージェントに委任してよい。
- **TODO化**: 「store とトランザクション」「API とテスト（infra でコミット）」「CLI とテスト（tools でコミット）」の 3 項目。

## 実行中に判明した変更

- イシューに `revision` は持たせない。付け替えは `member_count` だけ、編集はそれ以外の項目だけを更新するので、編集の条件は `version` で足りる。付け替えはイシューの `version`・`updated_at` を変えない（一覧は、イシュー自体の更新順）。
- 作成と付け替えの失敗は `CancellationReasons` の位置で見分けず、`Conflict` として読み直す。
- `DELETE /issues/{id}` は 5 秒で掃除を打ち切り、応答の `remaining` に残りの件数を返す（200 件だと Lambda の制限時間 10 秒に近づくため）。同じ削除をもう一度呼べば続きを外す。Step4 の UI で扱う。
- `POST /requests/{id}/issue` は `issue_id` のキーを必須にする（書き忘れで外れないように、`null` を明示する）。イシューの `body` は任意。
- イシューの詳細の `requests` は、依頼の一覧と同じ形・同じ順（UI では `unread` も付く）。
- CLI の `issue edit` は、応答を失って送り直した編集が `version_conflict` になっても、最新の内容が指定どおりなら成功とみなす。
- イシューの見本は `just dev` に入れた。`infra/agent-mailbox/README.md` の API の表は Step6 で更新する。
