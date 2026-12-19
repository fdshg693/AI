---
type: Plan Step
status: ready
---

# Step 2: Web UI

## やること

1. 依頼の作成・編集で、宛先の種別と受信可能時刻を入力できるようにする。
2. 詳細の返信欄で、宛先と受信可能時刻を任意で指定できるようにする。閉じておき、省いたときの届け先を文で示す。
3. 一覧に依頼の宛先の種別と受信可能時刻、詳細に各メッセージの宛先と時刻を出す。人間宛で未着手のものに「対応待ち」、時刻前のものに「受信待ち」を付ける。
4. 未着手の依頼を「完了にする」で閉じられるようにする。

## 読むべきファイル・実行推奨Grep

**画面の作り方を確認するため（優先度: 高）**

- 読む: `infra/agent-mailbox/web/js/views/form.js`・`detail.js`・`list.js` — 入力欄の共有、取り直しで入力を消さない工夫
- 読む: `infra/agent-mailbox/web/js/logic.js` — `ACTIONS`・`targetText`・`targetFrom`
- 読む: `infra/agent-mailbox/AGENTS.md` の「Web UI」 — CSP・`innerHTML` の禁止・見本に実名を書かない

**送り直しの規則を確認するため（優先度: 中）**

- Grep: `idPerContent` を `infra/agent-mailbox/web/` で

## 触るファイル

### 変更

- `infra/agent-mailbox/web/js/logic.js` — 種別と時刻の表示・変換、`ACTIONS` の `done` に `open` を足す
- `infra/agent-mailbox/web/js/views/form.js` — 種別と時刻の欄。宛先の欄は返信でも使えるように分ける
- `infra/agent-mailbox/web/js/views/detail.js`・`list.js`・`create.js` — 入力と表示
- `infra/agent-mailbox/web/styles.css` — バッジ
- `infra/agent-mailbox/web/tests/logic.test.js` — 変換と表示
- `infra/agent-mailbox/scripts/dev_server.py` — 見本に、人間宛・受信待ち・3 環境のやり取りを足す
- `infra/agent-mailbox/README.md` の「Web UI」

## 決定事項・注意点／落とし穴

| 決定                                                                   | 理由                                                                           |
| ---------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| 「対応待ち」は保存せず、状態・依頼の宛先・時刻から画面で求める | 読んだだけで消えると、対応を忘れる |
| 時刻の入力は `datetime-local`。ブラウザの時間帯で読み、UTC で送る      | 追加の部品が要らない                                                           |
| 宛先の欄を出すのは、返信・完了・却下・解放のとき。時刻は返信と解放だけ | API が受ける範囲に合わせる                                                     |

注意点:

- 返信の宛先がすべて空なら、`target` を送らない。`targetFrom` は空欄だと `{}` を返し、そのまま送ると「どこでも」になる。
- `idPerContent` に渡す内容へ、宛先と時刻も含める。含めないと、宛先だけ直した送り直しが同じ ID になり、サーバーは前の内容のまま成功を返す。
- 編集で時刻を空にしたら「すぐ」に戻す（`null` を送る）。省くと「変えない」になる。
- 編集欄は、知らない項目も含めて宛先を丸ごと送り直す。種別を落とさないこと。
- `detail.js` の `markRead` は人間が書いたものを除いている。人間が自分宛に書いた返信も既読にできるよう、この条件を見直す。サーバーが既読にしなかったもの（時刻前）を「既読済み」と覚えない。

## ルール更新ポイント

- なし（Step 1 で `AGENTS.md` を直す）

## 進め方

- **実行主体**: メインのエージェント。確認は `just test-web` と、`just dev` の画面で行う。
- **TODO化**: 「作成・編集」「返信の宛先と完了」「一覧と詳細の表示」の 3 項目。
