---
type: Plan Step
---

# Step 6: 文書・版・配備

## やること

- `infra/agent-mailbox/README.md` の API の表（新経路・新しい本文の項目）と Web UI の画面表を更新する。Step1 の分（`inbox` の `scope`・応答の `scope`、`read` の `force`、`done` が端末でも `open` からできること、403 `not_allowed` を返さなくなったこと、「Web UI 用」の節の「`done` は未着手の依頼にも使える」の書き分け）と、Step3 の分（`/issues`、`POST /requests/{id}/issue`、作成の `issue_id`、応答の `issue_id`・`remaining`、409 `issue_full`）、Step4 の分（イシューの画面、全状態での依頼の編集、メッセージの編集・削除、「未読」の説明を「最後のメッセージ」から「通知の付いたメッセージ」へ直す）、Step5 の分（`GET /attention`、「人間宛」の画面と件数の表示）も含む。
- `tools/agent-mailbox/README.md`・`AI_HELP_NOTES` は Step1・3 で更新済みのものを、読み直して食い違いが無いかだけ見る。
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md` と同じフォルダの `README.md`（設計意図）を直し、`meta.version` を上げる。プラグインの `plugin.json` の版を上げる必要があるかは `changing-skills-and-tools` の手順で確かめる。
- `tools/agent-mailbox/pyproject.toml` の minor を手で上げる。
- `infra/agent-mailbox` で `just test`・`just plan`・`just apply`（Lambda の更新だけで、削除・作り直しが無いことを plan で確かめる）・`just web-deploy`。
- tools の `main` に CLI が入りタグができた後、`lambda/versions.py` の `RECOMMENDED_CLI` を上げて再度 `just apply`。
- 各サブモジュールでコミットし、アンブレラでポインタを更新する。

## 読むべきファイル・実行推奨Grep

**手順と規則（優先度: 高）**

- 読む: `infra/agent-mailbox/AGENTS.md`「CLI の版」「実機での確認」
- 読む: `maintenance/plugin/skills/committing/SKILL.md`（2 段階コミット）
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`（スキルとツールの変更手順）

**直す箇所（優先度: 中）**

- Grep: `claim できない`・`できる人`・`宛先の端末` を `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md` と `tools/agent-mailbox/` で — 撤廃した制限の記述の残り

## 触るファイル

### 変更

- `infra/agent-mailbox/README.md`
- `infra/agent-mailbox/lambda/versions.py`（タグの後）
- `tools/agent-mailbox/README.md`・`pyproject.toml`
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`・`README.md`

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                                                                                                                                                                                                                                                       | 理由                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------- |
| `MINIMUM_CLI` は上げない                                                                                                                                                                                                                                                                                                                         | API の変更はすべて追加。古い CLI と受信フックはそのまま動く |
| スキルの「着手者が別にいる依頼は `claim` できない」は残す（`already_claimed` は状態の検査として残る）。そのうえで「ほかの環境が着手した依頼も `done`・`decline`・`release` でき、ほかの環境宛の依頼も読める・`show --mark-read` で既読にできる。ただしユーザーの了承を得てから」を書き足す。届いた依頼を報告して了承を得てから操作する手順は残す | 権限は撤廃したが、勝手に他環境の作業を奪わない運用は保つ    |
| 配備は Lambda を先、Web UI を後                                                                                                                                                                                                                                                                                                                  | 新しい UI が古い API を呼ぶと 404 になる                    |
| 実機での確認は続けて呼ぶと 429 に当たる。間を空けて、`inbox --all`・`show --mark-read`・`issue` を 1 回ずつ確かめる                                                                                                                                                                                                                              | AGENTS.md「実機での確認」                                   |

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`: 上の表のとおり。スキル本文にスキル外のパスを書かない
- 発行済みの URL を文書・コミットメッセージに書かない（AGENTS.md）

## 作業単位

- [x] 文書とスキルの更新
- [x] 版上げ（CLI 0.4.0）と配備
- [x] 推奨版 `RECOMMENDED_CLI` の引き上げと再配備（`agent-mailbox-v0.4.0` のタグができた後）、ポインタの更新

## 進め方

- **実行主体**: メインのエージェント。`just apply`・`just web-deploy` は外部に影響するので、実行前にユーザーの確認を取る。
- **TODO化**: 「文書とスキル」「版と配備」「推奨版の引き上げ」「ポインタ更新」の 4 項目。

## 現在の状況（2026-12-26）

| 項目             | 状況                                                                                                                                                                                                                                 |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 文書とスキル     | 済み。スキルは 1.2.0                                                                                                                                                                                                                 |
| 版と配備         | 済み。CLI は 0.4.0。Lambda の更新 1 件だけを適用し、続けて Web UI を配った。実機で `inbox --all`・`show --mark-read`（未読の無い依頼で）・`issue` の作成・表示・終了・一覧が動いた。配備後の Web UI は、ブラウザではまだ開いていない |
| ポインタ更新     | 済み                                                                                                                                                                                                                                 |
| 推奨版の引き上げ | 済み。`agent-mailbox-v0.4.0` のタグが tools の `main` にあることを確かめ、`RECOMMENDED_CLI` を `0.4.0` にして `just apply`（Lambda の更新 1 件だけ）                                                                                 |

## 実行中に判明した変更

- `my-tools` の `plugin.json` の版は上げない。`changing-skills-and-tools` の手順に求める記述が無く、これまでのスキルの変更でも上げていない。
- 終了コード 2 の説明（`tools/agent-mailbox/README.md` と `AI_HELP_NOTES`）に「この端末ではできない操作」が残っていたので消した。
