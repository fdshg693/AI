---
type: Plan Step
status: implementing-done
---

# Step 1: 端末の操作制限を外し、ほかの環境宛も扱えるようにする

## やること

- サーバー: `states.check` から「宛先の端末・着手した端末・送った端末」の比較を外し、状態遷移の検査だけにする（`claim`・`release`・`done`・`decline`・`cancel`・`reopen` をどの端末からもできる）。`done` の `open` からの直接完了も端末に許す。
- サーバー: `mark_read` に「明示の既読」を足す。`POST /api/device/requests/{id}/read` に `force: true` があれば、AI 宛（`audience` が `human` 以外）の通知を、このセッションに宛てたものでなくても既読にする。時刻前の扱いは今どおり。
- サーバー: `POST /api/device/inbox` に `scope: "all"` を足す。宛先の照合（`states.matches`・`is_told`・`is_mine` の `for_session`）を外し、人間宛を除く未着手・着手中・未読の返信を全環境分返す。既定（`scope` なし）は今のまま。
- CLI: `inbox --all`、`show --mark-read`（ほかの環境宛の通知も既読にする）を足す。`render.inbox` で、全件表示のときは各項目に宛先を出す。
- CLI の `AI_HELP_NOTES`・README の「できる人」を直す。

## 読むべきファイル・実行推奨Grep

**変える規則を確かめるため（優先度: 高）**

- 読む: `infra/agent-mailbox/lambda/states.py` — `check`・`already_claimed`・`matches`・`is_told`・`_is_sender`。`_is_sender` は「どちら側が書いたか」の推定で、`check` を緩めても宛先の既定（`default_target`）に使い続ける
- 読む: `infra/agent-mailbox/lambda/mailbox.py` — `inbox`・`mark_read`・`write`（`states.check` の呼び先）
- 読む: `infra/agent-mailbox/tests/test_mailbox.py` — `ALLOWED`・`test_transitions`、`not_allowed` を期待するテスト（Grep: `not_allowed`、`403`）

**CLI 側（優先度: 中）**

- 読む: `tools/agent-mailbox/agent_mailbox/cli.py` — `cmd_inbox`・`cmd_show`・`_refused`・`AI_HELP_NOTES`・`build_parser`
- 読む: `tools/agent-mailbox/agent_mailbox/render.py` — `inbox`・`target`（宛先の 1 行表示）
- 読む: `tools/agent-mailbox/tests/test_cli.py`・`test_render.py`

**変えないものの確認（優先度: 低）**

- Grep: `api/device/inbox` を `agent-compat/hooks/agent-tooling` で — 受信フックは `scope` を送らないので今のままになることを確かめる

## 触るファイル

### 変更

- `infra/agent-mailbox/lambda/states.py` — `check` から端末の比較を外す。`not_allowed` を返す経路を消す。`_is_sender` を、送信元が状態を変える操作をしたときにも直す
- `infra/agent-mailbox/lambda/mailbox.py` — `inbox(actor, scope)`、`mark_read(..., force)`
- `infra/agent-mailbox/lambda/handler.py` — `inbox` と `read` の本文から `scope`・`force` を読む（検証付き）
- `infra/agent-mailbox/tests/test_mailbox.py` — 端末違いの操作が通るテスト、`scope: all`、`force` の既読、人間宛は `force` でも既読にならないこと
- `tools/agent-mailbox/agent_mailbox/cli.py` — `inbox --all`・`show --mark-read`、`AI_HELP_NOTES` の「できる人」
- `tools/agent-mailbox/agent_mailbox/render.py` — 全件表示で宛先を添える
- `tools/agent-mailbox/tests/test_cli.py`・`test_render.py`
- `tools/agent-mailbox/README.md` — コマンド表・オプション

## 決定事項・注意点／落とし穴

| 決定・注意                                                               | 理由                                                                                                    |
| ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------- |
| 端末 API の `not_allowed`（403）は返さなくなるが、エラーコード自体は残す | 古い CLI の `_refused` が扱っているだけで害が無い。将来の別の拒否にも使える                             |
| `already_claimed` は残す                                                 | 権限ではなく、二重着手を防ぐ状態の検査                                                                  |
| 全件の `inbox` は `MAX_INBOX` の打ち切りを今どおり使う                   | 全環境分は件数が増える。`*_total` で打ち切りを示す既存の形のまま                                        |
| `scope: all` でも `is_held`（時刻前）は除く                              | 時刻前を見せたいなら `list` で足りる。`inbox` は「今知るべきもの」の意味を保つ                          |
| 受信フックは変えない                                                     | 要望「フックで自動に入る内容を制限するだけ」。フックは `scope` を送らない                               |
| 古いサーバーは `scope`・`force` を無視する                               | CLI は応答に全件の印（例: `scope: "all"` の返し）が無ければ警告する。既存の `warn_ignored` と同じ考え方 |

- `states.check` の `done`・`open`・UI の特例は、端末にも開くので特例ごと消せる。`test_transitions` の `ALLOWED` に `("open", "done"): "done"` を足す（AGENTS.md の正本の規則どおり、表と同時に直す）。
- **`_is_sender` の修正が要る。** 今は「`check` を通るのは着手者だけ」を前提に、`claimer` がいて `action != REPLY` なら `False`（`# only the claiming side gets this far`）を返す。端末の比較を外すと、送信元の端末も着手済みの依頼に `done`・`decline`・`release` を打てる。そのままだと `default_target` が送信元自身に宛て、着手者に知らせない。送信元が書いたと判定できるときは、状態を変える操作でも着手者に宛てるように `_is_sender` を直す（同じ端末が両側にいるときの見分け方は返信と同じ）。`test_default_target` に「送信元が他人の着手を `done`・`decline`・`release` する」「第三の端末が `done`・`decline` する（送信元に返る）」を足す。
- `render.inbox` の着手中の欄の見出しが「自分が着手したもの」と読めるなら、`--all` のときは「着手中（全環境）」などに変え、着手者を添える。
- `claim` の `claimer.repo` は宛先のリポジトリがセッションに無ければ `None` になる（`states.after`）。ほかのリポジトリから着手したときに、着手中の表示（`is_mine` の `for_session`）でどこにも出なくなることがあるので、テストで挙動を固定し、必要なら `origin` を入れる。

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`「状態遷移」: 「できる人」列を「どの端末・UI でも」に直し、「権限は端末だけで見る」の箇条を「宛先は通知の範囲だけを決め、操作の権限には使わない」に置き換える
- `infra/agent-mailbox/AGENTS.md`「宛先と通知」: `scope: all`・`force` の既読の規則（人間宛は UI だけ、時刻前は既読にしない）
- `tools/agent-mailbox/cli.py` の `AI_HELP_NOTES`: 「できる人」の行、`inbox --all`・`show --mark-read`

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「サーバーの規則とテスト（infra でコミット）」「CLI とテスト（tools でコミット）」の 2 項目。

## 実行中に判明した変更

- 着手者のリポジトリは、宛先のリポジトリがセッションに無ければ `None` ではなく着手したセッションの `origin` になる（`Actor.party`）。着手したリポジトリの `inbox` に出続けるので `origin` を入れる修正は不要で、`test_claim_outside_the_addressed_repository` で固定した。`infra/agent-mailbox/AGENTS.md` の「状態遷移」にも書いた。
- 古いサーバーの見分けは、`inbox` の応答に `scope`（`session`／`all`）、`force` 付きの `read` の応答に `force: true` を返して行う。CLI はこれが無ければ警告する。
- `tools/agent-mailbox/README.md` のコマンド表・使い方も、CLI と同じコミットで直した（Step6 は読み直しだけ）。`infra/agent-mailbox/README.md` の API の表（`scope`・`force`、`done` の `open` から、403 `not_allowed`）は Step6 のまま。
