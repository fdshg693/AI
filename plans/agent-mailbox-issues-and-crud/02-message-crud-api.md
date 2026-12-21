---
type: Plan Step
status: implementing-done
---

# Step 2: 依頼本体とメッセージ 1 件ずつの編集・削除の API

## やること

- `PATCH /api/ui/requests/{id}` を全状態で使えるようにする。`title`・`body`・`target` はどの状態でも、`not_before` は `open` のときだけ変えられる。
- `PATCH /api/ui/requests/{id}/messages/{mid}` を足す。本文は `version`（依頼の版）と、変える `body`・`target`・`not_before`。
- `DELETE /api/ui/requests/{id}/messages/{mid}` を足す。本文は `version`。
- メッセージの作成は既存の `POST .../messages`（返信）が担うので足さない。
- 通知（`notice`）を編集・削除に合わせて直す。

## 読むべきファイル・実行推奨Grep

**書き込みの規則（優先度: 高）**

- 読む: `infra/agent-mailbox/AGENTS.md` — 「状態遷移」の `store.commit` 経由の規則、「宛先と通知」
- 読む: `infra/agent-mailbox/lambda/store.py` — `commit`（`revision` 条件、メッセージの `attribute_not_exists`、通知の差し替え）、`_change_item`
- 読む: `infra/agent-mailbox/lambda/mailbox.py` — `edit`（既存の依頼編集。`version_conflict` の返し方）、`write`（通知の作り方・`exclude_branch`・`from`）、`detail`

**影響範囲（優先度: 中）**

- 読む: `infra/agent-mailbox/lambda/handler.py` — `_edit`・`ROUTES`（経路の正規表現と 405 の扱い）
- 読む: `infra/agent-mailbox/tests/test_auth.py` — 全経路が未認証で 401 になるテスト（新経路も自動で対象になるか）
- Grep: `claim_id` — 着手のメッセージを消したときに再送の判定が壊れないか

## 触るファイル

### 変更

- `infra/agent-mailbox/lambda/store.py` — `commit` に「既存メッセージの差し替え（`attribute_exists` 条件）」と「メッセージの削除」を渡せるようにする。直接の更新関数は足さない
- `infra/agent-mailbox/lambda/mailbox.py` — `edit` の状態制限を緩める。`edit_message`・`delete_message` を足す。`detail` に `notice_message_id` を足す
- `infra/agent-mailbox/lambda/handler.py` — 2 経路を `ui` に足す
- `infra/agent-mailbox/lambda/validate.py` — 必要なら変更項目の検証を共通化
- `infra/agent-mailbox/tests/test_mailbox.py` — 編集・削除・版の競合・通知の追従・状態が戻らないこと

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                                                                                                | 理由                                                                                                                                                                                         |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 楽観ロックは依頼の `version`。メッセージの編集・削除も依頼の `version` と `revision` を上げる                                                                                             | 1 トランザクションの比較で済む。一覧の「更新」順にも反映される                                                                                                                               |
| メッセージには `edited_at` を付け、UI に「編集済み」を出す                                                                                                                                | 書き換えた事実を残す                                                                                                                                                                         |
| 削除は項目を消す（論理削除にしない）。`message_count` を 1 減らす                                                                                                                         | 「自由な CRUD」。上限（200 件）の数え方も実数に合わせる                                                                                                                                      |
| 状態は戻さない。完了報告を消しても `done` のまま                                                                                                                                          | 状態をメッセージから再計算する仕組みが無い。UI 側で注意を出す（Step4）                                                                                                                       |
| 現在の着手（`request.claim_id` と同じ ID）の `claimed` メッセージは削除を断る（409 `invalid_state`）                                                                                      | `write` の再送判定が `claim_id` と既存メッセージで二重着手を防いでいる。消すと同じ着手の再送が `already_claimed` になる                                                                      |
| 通知が指すメッセージの本文だけを編集したら、通知の `preview` を直す。この `Put` には `message_id = :mid` を条件に付け、外れたら（その間に既読で消えたなど）`Conflict` として読み直す      | `commit` の通知の `Put` は無条件なので、`mark_read`（トランザクション外の `delete_notice`）の直後に書くと、既読の通知を作り直して未読に戻してしまう                                          |
| 最後のメッセージの `target`・`not_before` を変えたら、通知を条件なしで作り直す（未読に戻る）。`author` と `exclude_branch` は元のメッセージのものを残す                                   | 宛先を変えたのは、新しい宛先に知らせ直すため。`is_told` は `author` と `exclude_branch` を使う                                                                                               |
| 編集できる項目は種類で決める。本文はすべて。`target` は `reply`・`done`・`declined`・`released`（`TAKES_TARGET`）、`not_before` は `reply`・`released`（`TAKES_TIME`）。ほかは 400 で断る | 着手に宛先を付ける、などの意味の無い編集を防ぐ                                                                                                                                               |
| 詳細の応答（UI）に、通知が付いているメッセージの ID（`notice_message_id`、無ければ `null`）を足す                                                                                         | Web UI の未読の判定（`logic.js` の `messageToRead`）は「通知は最後のメッセージにある」と仮定している。削除で通知を戻さないと食い違うので、判定の正本をサーバーに寄せる（Step4 で UI を直す） |
| 通知が指すメッセージを削除したら通知を消す。1 つ前のメッセージに通知を戻さない                                                                                                            | 前のメッセージは既に読まれた可能性があり、戻すと既読が復活する。単純さを優先                                                                                                                 |
| 最後でないメッセージの `target`・`not_before` を変えても通知は作らない                                                                                                                    | 通知は最後のメッセージだけが持つ。記録の訂正として扱う                                                                                                                                       |
| 依頼本体の `target` を `claimed` 以降で変えても、着手者・通知は変えない                                                                                                                   | 宛先は未着手の間の知らせ先。引き継ぎは `release` が担う                                                                                                                                      |

- 依頼本体の `body` 変更は今どおり `preview` を作り直す。`expires_at` は変えない（閉じた依頼を編集しても 90 日の期限は延びない）。
- メッセージの `expires_at` は依頼と同じ値のまま差し替える（`sync_expiry` の前提を崩さない）。
- 削除したメッセージ ID の再送（応答を失った返信の送り直し）は、返信なら新しいメッセージとして作られ、状態を変える操作（`done` など）なら `states.check` が `invalid_state` を返して CLI には失敗に見える。UI の削除は人の操作で、送り直しは数秒以内なので実害は無いとみなし、両方を AGENTS.md に注意として書く。

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`「宛先と通知」: メッセージの編集・削除で通知をどう直すか（上の表の通知の行）。本文だけの編集の通知の `Put` は条件付き
- `infra/agent-mailbox/AGENTS.md`「状態遷移」: 「メッセージを編集・削除しても状態は戻らない」「現在の着手のメッセージは消せない」

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「store.commit の拡張」「依頼編集の緩和」「メッセージの編集・削除と通知」の 3 項目。infra の中で 1 コミットにまとめてよい。

## 実行中に判明した変更

- `released` メッセージの `target`・`not_before` の編集は記録の訂正だけにし、最後のメッセージでも通知を作らない（`write` も解放では通知を作らず、依頼の宛先で知らせ直すため）。`infra/agent-mailbox/AGENTS.md`「宛先と通知」に反映。
- 応答の形: 編集は `request` と `message`、削除は `request` と `deleted`。端末 API にはこの経路が無いので 404（405 ではない）。README の API 表は Step6 で更新する。
