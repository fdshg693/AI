---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-open-device-permissions.md](01-open-device-permissions.md) — 端末の操作制限を外し、AI がほかの環境宛の依頼も読む・既読にする・操作できるようにする
- [x] [02-message-crud-api.md](02-message-crud-api.md) — 依頼本体（全状態）とメッセージ 1 件ずつの編集・削除の API
- [x] [03-issues.md](03-issues.md) — イシューのデータ・API・CLI（依頼スレッドを束ねる）
- [x] [04-web-ui-crud-and-issues.md](04-web-ui-crud-and-issues.md) — Web UI でメッセージの編集・削除とイシュー画面
- [x] [05-human-tab.md](05-human-tab.md) — Web UI の「人間宛」タブと件数の表示
- [ ] [06-release.md](06-release.md) — 文書・版・配備

# agent-mailbox の改善（メッセージの CRUD・受信制限の撤廃・イシュー・人間宛タブ）実装プラン - 概要

## 要件

- ユーザーが Web UI から、依頼の最初の本文だけでなく、その後の返信・完了報告などのメッセージも 1 件ずつ編集・削除できる。依頼本体は状態を問わず編集できる。
- AI（CLI）は、自分の環境宛でない依頼・返信も読める・既読にできる・着手などの操作ができる。宛先は「受信フックが自動で知らせる範囲」を決めるだけで、権限の境界にしない。
- イシューを作り、依頼スレッドを紐づけられる。1 つのイシューに複数の依頼スレッドをまとめる。Web UI と CLI の両方から扱う。
- Web UI に人間宛の依頼だけを出す別タブを作り、ほかの画面でも人間宛の依頼があることがタブの件数表示などでわかる。

## 実装ステップ

1. [01-open-device-permissions.md](01-open-device-permissions.md) — `states.check` から端末の比較を外す。既読化と `inbox --all` で、ほかの環境宛も扱えるようにする（サーバー＋CLI）
2. [02-message-crud-api.md](02-message-crud-api.md) — `PATCH`/`DELETE /api/ui/requests/{id}/messages/{mid}` と、依頼本体の編集の状態制限の緩和（サーバー）
3. [03-issues.md](03-issues.md) — `issue#<id>` パーティション、UI・端末の API、CLI の `issue` コマンドと `send --issue`（サーバー＋CLI）
4. [04-web-ui-crud-and-issues.md](04-web-ui-crud-and-issues.md) — 詳細画面のメッセージ編集・削除、イシュー一覧・詳細・紐づけ（Web UI）
5. [05-human-tab.md](05-human-tab.md) — `GET /api/ui/attention` と「人間宛」タブ、ナビの件数バッジ・一覧画面の案内・タブ名の件数（サーバー＋Web UI）
6. [06-release.md](06-release.md) — README・AGENTS・スキル・`--ai-help` の更新、CLI の minor 版上げ、`just apply`・`just web-deploy`、推奨版の引き上げ

01 は 02〜05 と独立。04 は 02・03 の後。05 は 04 と並行できるが、ナビの変更が重なるので 04 の後に置く。06 は最後。

## 主要な決定事項

| 決定                                                                                                                               | 理由                                                                                                                                                                                 |
| ---------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 端末の操作制限（`states.check` の端末の比較）をすべて外し、状態遷移の検査だけを残す                                                | ユーザーの要望「権限の境界にはしない」。宛先は通知（`inbox`・受信フック）の範囲だけを決める                                                                                          |
| 受信フックと `inbox` の既定の範囲は変えない                                                                                        | 「フックで自動に入る内容を制限するだけ」。全件を出すのは CLI の明示指定（`inbox --all`）だけにする                                                                                   |
| `show` の自動既読は今どおり自分宛の通知だけ。ほかの環境宛は `show --mark-read` で明示したときだけ既読にする                        | 覗いただけで、本来の宛先の環境が通知を失うのを防ぐ。権限ではなく既定の振る舞いの問題                                                                                                 |
| 送信元が他人の着手を閉じたときも着手者に知らせるよう、`states._is_sender` を直す                                                   | 今は「状態を変える操作は着手者しか書かない」前提で、端末の制限を外すと送信元自身に宛ててしまう                                                                                       |
| 人間宛（`audience: human`）の通知は今どおり UI だけが既読にできる                                                                  | 人間の「対応待ち」を AI が誤って消すと気づけなくなる。権限ではなく通知の持ち主の区別として残す                                                                                       |
| メッセージの編集・削除は Web UI の API だけに足す（端末 API・CLI には足さない）                                                    | 要望は「ユーザーが」。AI が返信を書き換えられるとやり取りの記録が信用できなくなる。必要になったら後で足す                                                                            |
| 通知が付いているメッセージの ID を詳細の応答で返し、UI の未読の判定の正本にする                                                    | メッセージの削除で「通知は最後のメッセージにある」の推定が崩れる                                                                                                                     |
| メッセージを編集・削除しても依頼の状態は戻さない                                                                                   | 状態はメッセージから再計算しない設計（`states.after`）。完了報告を消しても完了のまま。UI で注意を出す                                                                                |
| 楽観ロックは依頼の `version` で行う（メッセージ個別の版は持たない）                                                                | 依頼の `revision` 条件付き `store.commit` に乗せられ、既存の `version_conflict` をそのまま使える                                                                                     |
| イシューの件数（上限 200）はメタの `member_count` を条件付き `Update` で増減し、紐づけの項目には依頼の `expires_at` を写す         | `ConditionCheck` では数えられない。TTL で消えた依頼の紐づけが残り続けるのを防ぐ                                                                                                      |
| イシューは別パーティション `issue#<id>` に置き、依頼側に `issue_id`、イシュー側に紐づけの項目を持つ。付け替えは 1 トランザクション | 依頼の一覧索引 `lookup` の射影は残り 1 枠で、`issue_id` を足すと索引の作り直しになる（[infra/agent-mailbox/AGENTS.md](../../infra/agent-mailbox/AGENTS.md)「壊してはいけないこと」） |
| 1 つの依頼が属するイシューは 0 か 1                                                                                                | 「複数スレッドを 1 イシューにまとめる」には足りる。多対多は表示と付け替えが複雑になる                                                                                                |
| イシューは自動削除しない。依頼が 90 日で消えたら、紐づけはイシューの詳細を読むときに除外する                                       | イシューは束ねる見出しなので長く残す価値がある。依頼の TTL に合わせた掃除を足さない                                                                                                  |
| 人間宛タブと件数は、画面を開いた・戻った・「更新」を押したときだけ取り直す                                                         | 定期取得の禁止（流量制限が API 全体で毎秒 1 件）。[AGENTS.md](../../infra/agent-mailbox/AGENTS.md)「Web UI」                                                                         |
| API の変更はすべて追加で、`MINIMUM_CLI` は上げない。新しい CLI の minor を上げ、タグの後に `RECOMMENDED_CLI` を上げる              | 古い CLI・受信フックはそのまま動く。[AGENTS.md](../../infra/agent-mailbox/AGENTS.md)「CLI の版」                                                                                     |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `infra/agent-mailbox/lambda/issues.py`
- `infra/agent-mailbox/tests/test_issues.py`
- `infra/agent-mailbox/web/js/views/issues.js`
- `infra/agent-mailbox/web/js/views/issue.js`
- `infra/agent-mailbox/web/js/views/human.js`

### 変更

- `infra/agent-mailbox/lambda/states.py`・`mailbox.py`・`store.py`・`handler.py`・`validate.py`
- `infra/agent-mailbox/tests/test_mailbox.py`・`helpers.py`（`test_auth.py` は `ROUTES` から全経路を検査するので変更不要の見込み）
- `infra/agent-mailbox/scripts/dev_server.py`（見本のイシュー）
- `infra/agent-mailbox/web/index.html`・`styles.css`・`js/main.js`・`js/api.js`・`js/logic.js`・`js/dom.js`・`js/views/detail.js`・`js/views/list.js`・`js/views/create.js`
- `infra/agent-mailbox/web/tests/logic.test.js`・`api.test.js`
- `infra/agent-mailbox/lambda/versions.py`
- `infra/agent-mailbox/README.md`・`AGENTS.md`
- `tools/agent-mailbox/agent_mailbox/cli.py`・`render.py`
- `tools/agent-mailbox/tests/`（CLI のテスト）
- `tools/agent-mailbox/README.md`・`pyproject.toml`
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`・`README.md`

受信フック（`agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/agent_mailbox/`）は変えない。

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`（Step1・2・3・5）: 「状態遷移」表の「できる人」列、「宛先と通知」のメッセージ編集・削除時の通知の扱い、イシューのパーティションと付け替えの規則、`attention` の判定の正本
- `infra/agent-mailbox/README.md`（Step6）: API の表（新経路）、Web UI の画面表
- `tools/agent-mailbox/README.md` と `cli.py` の `AI_HELP_NOTES`（Step1・3 で、CLI を変えるのと同じコミットで更新。Step6 は読み直しだけ）: できる人、`inbox --all`・`show --mark-read`・`issue`・`send --issue`
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`・`README.md`（Step6）: `claim` の制限（着手済みは不可）は残し、ほかの環境の依頼も読める・既読にできる・着手後の操作（`done`・`decline`・`release`）ができる、ただしユーザーの了承を得てから、と書き足す。`meta.version` を上げる

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。サブモジュールが `infra` と `tools` に分かれるので、コミットは各サブモジュールの中でステップごとに行い、アンブレラのポインタ更新は Step6 でまとめる。
