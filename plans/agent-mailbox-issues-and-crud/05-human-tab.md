---
type: Plan Step
status: implementing-done
---

# Step 5: 「人間宛」タブと件数の表示

## やること

- サーバー: `GET /api/ui/attention` を足す。人間が対応すべき依頼を返す: (a) 人間宛（`target.audience == human`）で `open`・時刻が来ているもの（UI の「対応待ち」）、(b) 人間宛の未読の通知があるもの（UI の「未読」。依頼の状態は問わず、閉じた依頼の完了報告も含む）。応答は `requests`（一覧と同じ形に `reasons`（`waiting`・`unread` の配列）を付ける。両方に当たる依頼は 1 件にまとめ、両方を入れる）と `count`（依頼の件数）。
- Web UI: ナビに「人間宛」タブ（`#/human`）を足し、件数を数字のバッジで出す。件数が 1 以上ならタブを強調する。
- Web UI: 依頼一覧（ホーム）の上に「人間宛の依頼が N 件あります」の案内を出し、タブへのリンクにする。
- Web UI: 件数が 1 以上なら `document.title` を `(N) agent-mailbox` にする（ブラウザのタブでも気づける）。
- 件数は、画面を開いたとき・戻ったとき・「更新」を押したとき・操作の後に取り直す。

## 読むべきファイル・実行推奨Grep

**判定の正本（優先度: 高）**

- 読む: `infra/agent-mailbox/web/js/logic.js` — `waitingFor`・`messageToRead`（UI の「対応待ち」「未読」の判定）
- 読む: `infra/agent-mailbox/lambda/mailbox.py` — `listing` の `unread`（`store.notices(human=True)`）、`inbox`（`by_status` と `get_requests` で判定し直す流れ）
- 読む: `infra/agent-mailbox/lambda/states.py` — `is_held`・`for_human`

**画面（優先度: 中）**

- 読む: `infra/agent-mailbox/web/js/main.js` — `show`・`refresh`・`visibilitychange`（件数の取り直しを差し込む場所）
- 読む: `infra/agent-mailbox/web/index.html`・`styles.css` の `.badge`

## 触るファイル

### 新規

- `infra/agent-mailbox/web/js/views/human.js` — 人間宛の一覧（理由ごとに「対応待ち」「未読」で分ける）

### 変更

- `infra/agent-mailbox/lambda/mailbox.py` — `attention()`
- `infra/agent-mailbox/lambda/handler.py` — `ui` の経路
- `infra/agent-mailbox/tests/test_mailbox.py` — (a) は時刻前・閉じたものを除く、(b) は閉じた依頼の完了報告も出す、両方に当たる依頼は 1 件、既読で (b) が消える、AI 宛は出ない
- `infra/agent-mailbox/web/index.html` — タブとバッジの置き場
- `infra/agent-mailbox/web/js/main.js` — `VIEWS`、件数の取り直しとナビ・タイトルへの反映
- `infra/agent-mailbox/web/js/api.js`・`logic.js`（経路）
- `infra/agent-mailbox/web/js/views/list.js` — ホームの案内
- `infra/agent-mailbox/web/js/views/detail.js` — 既読・操作の後に件数を取り直す
- `infra/agent-mailbox/web/styles.css` — 強調表示
- `infra/agent-mailbox/web/tests/logic.test.js`・`api.test.js`

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                               | 理由                                                                                                |
| -------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| 判定はサーバーに 1 つ置き（`attention`）、タブ・件数・ホームの案内はその応答だけを使う                   | 3 か所で数え方が食い違わないように。一覧のページングに頼ると件数が数えきれない                      |
| 人間宛で `claimed` のものは対象にしない                                                                  | UI は着手できず、人間宛の依頼が `claimed` になるのは AI が着手したときだけ。その場合は AI の担当    |
| 「人間宛」は `target.audience == human` の依頼と、人間宛の通知。人間宛でない依頼の AI 宛の返信は含めない | 要望「人間宛の依頼がある場合」                                                                      |
| 定期取得はしない。件数は画面の表示・復帰・更新・操作の後だけ取り直す                                     | 流量制限（毎秒 1 件）と AGENTS.md の規則                                                            |
| 件数の取得は失敗しても画面を壊さず、バッジを消すだけにする                                               | 件数は補助の表示（バースト 20 件なので同時取得で 429 になることはまず無いが、通信の失敗はありうる） |
| 「対応待ち」は読んでも消えない（完了・却下で閉じる）ことを人間宛タブにも書く                             | 既存の UI の規則（README「Web UI」）                                                                |

- `attention` は `by_status(open)` を全件たどる。人間宛かどうかは索引に射影済みの `target` で絞り、`not_before` は `get_requests` で本体から読む（`inbox` と同じ流れ）。

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`「Web UI」: 「人間宛」の判定の正本は `mailbox.attention`。`logic.js` の `waitingFor`・`messageToRead` と食い違わせない
- `infra/agent-mailbox/README.md`「Web UI」の画面表（Step6 でまとめて）

## 進め方

- **実行主体**: メインのエージェント。`just dev` で確かめる。
- **TODO化**: 「attention の API とテスト」「タブ・バッジ・案内」の 2 項目。infra でコミット。

## 実行中に判明した変更

- `attention` の取得は `main.js` の 1 か所だけにし、同じ応答をバッジ・タブ名・開いている画面（人間宛・依頼一覧）へ渡す。画面ごとに取ると、件数が食い違い、要求も増える。
- 詳細画面は、既読・返信・状態の変更・編集・メッセージの削除の後に `changed()` で件数を取り直す（`detail.js` を触るファイルに追加）。
- 両方の理由に当たる依頼は、タブでは「対応待ち」にだけ「未読」の印付きで出す。行の数を件数と合わせるため。
- 応答の各依頼には、一覧と同じ `unread` も付ける（行の描画を共用するため）。
