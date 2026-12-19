---
type: Plan Step
status: implementing-done
---

# Step 4: 受信フック

## やること

お知らせの文面に、宛先の種別・返信の宛先・受信可能時刻を足す。返信の案内に、宛先を省くと依頼元に届くことを足す。何を知らせるかの判定はサーバーが行うので、取得の処理は変えない。応答の `replies[].messages` に、宛先 `target` と受信可能時刻 `not_before`（無ければ `null`）が入る（Step 1）。

## 読むべきファイル・実行推奨Grep

**文面の制約を確認するため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/agent_mailbox/text.py` — 4,000 文字・5 件の制限と `GUIDE`
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md` の `agent_mailbox` の節

## 触るファイル

### 変更

- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/agent_mailbox/text.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`
- `agent-compat/hooks/agent-tooling/tests/test_agent_mailbox.py`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/` — 生成（`just --justfile agent-compat/hooks/agent-tooling/justfile generate`）

## 決定事項・注意点／落とし穴

| 決定                                         | 理由                                                                    |
| -------------------------------------------- | ----------------------------------------------------------------------- |
| 人間宛と受信待ちの件数は出さない             | 要件は「AI に自動で知らせない」。件数だけでも AI が触れるきっかけになる |
| 返信には、依頼の宛先に加えて返信の宛先を出す | 依頼の宛先だけだと、別の環境宛の返信に見える                            |
| 新しい項目が応答に無くても、今の文面で出す   | サーバーとフックの更新順に依存させない                                  |

注意点:

- 囲みの外に出すのは、1 行にした送信元・宛先と時刻だけ。
- CLI の `render.target`・`render.addressed` と同じ言葉を使い、両方のテストに同じ期待値を置く（`tools/agent-mailbox/tests/test_render.py` の `test_target_with_an_audience`・`test_addressed`）。宛先が `null` か項目が無ければ、その行を出さない。

## 実行中に判明した変更

- `scenarios/README.md` の、CLI とそろえている規則の説明にも、宛先と時刻の出し方を足した。
- 依頼元が宛先を省いて書くと着手者に届くので、案内文には「依頼元に届く（依頼元が書くと着手者）」と書いた。
- 返信に宛先と時刻が付いて文面が長くなるので、サーバーが許す最大長の返信でも 4,000 文字に収まることをテストに足した。

## ルール更新ポイント

- `hooks/AGENTS.md` の `agent_mailbox` の節: 囲みの外に出すものに時刻を足す（今は「送信元・宛先だけ」）

## 進め方

- **実行主体**: メインのエージェント。`just --justfile agent-compat/hooks/agent-tooling/justfile test` で確かめる。
- **TODO化**: 1 項目。
