---
type: Plan Step
status: implementing-done
---

# Step 4: Web UI でメッセージの編集・削除とイシュー画面

## やること

- 詳細画面: 各メッセージに「編集」「削除」を付ける。編集は本文・宛先・受信可能時刻。編集済みの印を出す。依頼本体の「編集」を全状態で出す（`not_before` は `open` だけ）。
- 詳細画面: 属するイシューを表示し、付け替え（イシューを選ぶ・外す）ができる。
- 新しい依頼の作成でイシューを選べる。
- イシュー一覧（`#/issues`）・イシュー詳細（`#/i/{id}`）・新しいイシュー（`#/issues/new`）の画面。詳細は本文・状態・属する依頼の一覧（一覧画面の行と同じ見た目）、編集・閉じる・再開・削除。
- ナビに「イシュー」を足す。

## 読むべきファイル・実行推奨Grep

**画面の作り（優先度: 高）**

- 読む: `infra/agent-mailbox/AGENTS.md`「Web UI」— `h` だけで DOM を作る、CSP、ハッシュ遷移、取り直しで入力を消さない、送り直しの ID（`idPerContent`）、編集は自動で送り直さない
- 読む: `infra/agent-mailbox/web/js/views/detail.js` — `edit`（依頼の編集フォーム、`editing` で取り直しを止める仕組み）、`renderThread`、`renderButtons`
- 読む: `infra/agent-mailbox/web/js/views/form.js` — 宛先・時刻の入力欄の共通部品
- 読む: `infra/agent-mailbox/web/js/logic.js` — `parseRoute`・`listHash`・`ACTIONS`

**API の呼び方（優先度: 中）**

- 読む: `infra/agent-mailbox/web/js/api.js` — `call` の `unsafe`、`edit`
- 読む: `infra/agent-mailbox/web/js/views/list.js` — 行の描画（イシュー詳細で使い回す）
- 読む: `infra/agent-mailbox/web/tests/logic.test.js`・`api.test.js`

## 触るファイル

### 新規

- `infra/agent-mailbox/web/js/views/issues.js` — イシュー一覧と作成
- `infra/agent-mailbox/web/js/views/issue.js` — イシュー詳細

### 変更

- `infra/agent-mailbox/web/index.html` — ナビに「イシュー」
- `infra/agent-mailbox/web/js/main.js` — `VIEWS` に足す
- `infra/agent-mailbox/web/js/logic.js` — 経路の解析、メッセージを消せるか（現在の着手は不可）・どの項目を編集できるか（種類ごと）の判定、`messageToRead` を詳細の `notice_message_id` で判定するように直す
- `infra/agent-mailbox/web/js/api.js` — メッセージの編集・削除、イシューの各操作、付け替え
- `infra/agent-mailbox/web/js/views/detail.js` — メッセージの編集・削除、全状態の依頼編集、イシューの表示と付け替え
- `infra/agent-mailbox/web/js/views/list.js` — 行の描画を書き出して共有し、行にイシュー名を出すかは任意（名前は一覧の応答に無いので出すなら ID の短縮だけ）
- `infra/agent-mailbox/web/js/views/create.js` — イシューの選択
- `infra/agent-mailbox/web/styles.css`
- `infra/agent-mailbox/web/tests/logic.test.js`・`api.test.js`

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                              | 理由                                                                           |
| ----------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| 状態を変えるメッセージ（完了報告・却下など）を消すときは、確認の文に「依頼の状態は戻りません」と書く                    | Step2 で状態を戻さないと決めたため                                             |
| 編集・削除は `version` を送り、`version_conflict` なら最新を読み直して入力を残したまま知らせる                          | 既存の依頼編集と同じ扱い                                                       |
| 編集・削除・付け替えは自動で送り直さない（`unsafe: true`）                                                              | AGENTS.md の規則。結果が変わる操作                                             |
| 編集中のメッセージの要素だけは、取り直しで描き直さない（ほかは新しくする）                                              | 「取り直しで入力中の欄を消さない」                                             |
| 未読（開いたら既読にするメッセージ）の判定は、詳細の応答の `notice_message_id` で行い、「最後のメッセージ」で推定しない | Step2 で通知のあるメッセージを消しても通知を前に戻さないので、推定だと食い違う |
| イシューの選択は、開いているイシューの一覧（`GET /issues?status=open`）から選ぶ `select` にする                         | 自由入力より誤りが少ない。件数が多くなったら検索を足す                         |
| イシューを削除した応答の `remaining` が 0 でなければ、もう一度削除を呼んで続きを外す                                    | 掃除は 5 秒で打ち切る（Step3）                                                 |
| 依頼の `issue_id` のイシューが 404 なら「削除済みのイシュー」と出し、外す・付け替えはできるようにする                   | 削除の掃除が途中で止まると残りうる（Step3）                                    |

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`「Web UI」: メッセージの編集・削除の可否の判定は `logic.js` にあり、`mailbox.py` の規則（現在の着手のメッセージは消せない、種類ごとの編集項目）を変えたら直す、と書き足す。未読の判定は `notice_message_id` が正本

## 進め方

- **実行主体**: メインのエージェント。`just dev` で画面を開いて確かめる（AWS に触れない）。
- **TODO化**: 「メッセージの編集・削除」「イシュー画面と付け替え」の 2 項目。infra でコミット。

## 実行中に判明した変更

- 編集中でも、そのメッセージ以外は取り直しで新しくする。スレッド全体を止めると、編集中に送った返信や届いた返信が見えない。
- メッセージの編集は、変えた項目だけを送る。宛先か時刻を送ると、値が同じでもサーバーが知らせ直すため。
- 現在の着手は、応答に `claim_id` が無いので「着手者がいるときの、最後の `claimed`」で判定する。
- 依頼の編集中に未着手でなくなったら、受信可能時刻の欄を外して、ほかの項目を保存できるようにする。
- 依頼一覧の行にイシューの ID は出さない（任意だった項目。短縮 ID では何のイシューか分からない）。
- 一覧のページングは `list.js` の `pagedList` に切り出し、イシュー一覧と共用する。
