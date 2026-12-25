---
type: Plan Step
---

# Step 5: 収集 API を `template` に対応させる（mac でデプロイ）

## やること

収集 API が種別 `template` のイベントとフィードバックを受け取れるようにし、デプロイする。コードとテストは Windows で直し、AWS の作業は mailbox で mac に引き継ぐ。

1. **Windows**: `handler.py` の種別に `template` を足し、テストを通してコミットする。
2. **Windows**: ユーザーの了承を得て、`infra` と、ほかに未 push のコミットがあるサブモジュール（`templates`・`tools`・`skills`）→ アンブレラの順に push する。
3. **Windows**: `agent-mailbox` で mac に依頼を送る（下の「依頼に書くこと」）。
4. **mac**: 依頼を受け、`just plan` → `just apply` でデプロイし、動作を確かめて `done` で結果を返す。
5. **Windows**: 結果を確かめて、このステップを完了にし、Step 6 に進む。

### 依頼に書くこと

- 目的: `template` の記録を受け取れるようにする。クライアント（Step 6）の公開はこのデプロイを待っている
- 対象: リポジトリ・ブランチ・`infra` のコミット、`infra/skill-tools-telemetry/`、このファイル
- 手順: 対象コミットを取り込む → `just test` → `just plan` → 差分が収集 Lambda のコードの更新だけだと確かめる → `just apply`
- 確認: `kind: template` の `event` と `fb` を 1 件ずつ送り、応答が 202 で `rejected` が空。従来の `skill` の `event` も同じく通る。目印になる `target`（`_deploy-check`）を使う
- やってはいけないこと: 収集 Lambda・Function URL・テーブルの作り直しや削除を含む plan の適用。想定外の差分があれば適用せずに返信する
- 返してほしいもの: apply した内容、確認の応答、残ったこと

## 読むべきファイル・実行推奨Grep

**受け側の変更を確かめるため（優先度: 高）**

- 読む: `infra/skill-tools-telemetry/lambda/handler.py` — `_EVENT_KINDS`・`_FB_KINDS`・`_TYPE_TEXT`（`version`・`agent` は任意なので、種別以外の変更は要らない見込み）
- 読む: `infra/skill-tools-telemetry/tests/test_handler.py` — 種別ごとのテストの形
- 読む: `infra/skill-tools-telemetry/README.md` — 「作成・変更」と「API」、Function URL を変えられない制約

**引き継ぎ方を合わせるため（優先度: 高）**

- 読む: スキル `agent-mailbox-cli`（`tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`） — 送る前の確認、本文に書くこと
- 実行: `agent-mailbox --ai-help` — 宛先の指定方法

## 触るファイル

### 変更

- `infra/skill-tools-telemetry/lambda/handler.py` — イベントと FB の種別に `template`
- `infra/skill-tools-telemetry/tests/test_handler.py` — `template` の正常系と、未知の種別が今までどおり拒否されること
- `infra/skill-tools-telemetry/README.md` — 種別の説明があれば更新する

## 決定事項・注意点／落とし穴

| 決定                                                                             | 理由                                                                                                                              |
| -------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------- |
| Step 6 のクライアントは、このデプロイの確認が済むまで公開しない（push もしない） | 受け側が知らない種別は 202 の `rejected` で返り、クライアントは送信済みとして片付ける。再送されないので、先に出すと記録が失われる |
| レコードの `schema` は `1` のまま                                                | 項目は増えず、種別の値が増えるだけ。古いクライアントもそのまま動く                                                                |
| AWS に触る作業はすべて mac で行う                                                | AWS の認証情報と `terraform.tfvars` が mac にある                                                                                 |
| 依頼は 1 件にまとめ、宛先の端末名は送る直前に確かめる                            | 端末名を推測で書かない。送る前に宛先・件名・本文をユーザーに見せる                                                                |

- mac の返事を待つ間に Step 4 を進めてよい。Step 6 は始めてもよいが、公開は待つ。
- 収集 Lambda が自動停止中（予約同時実行 0）だと、`apply` で再開する。plan にその差分が出たら、停止の理由を先にユーザーへ伝える。
- 確認で送る 2 件の FB・イベントは残る。FB は消えない設定なので、題名と本文に確認用と書く。

## 実行中に判明した変更

- `_SKILL_KINDS` は `template` も含むので `_EVENT_KINDS` に改名した。
- Step 1〜4 のコミットも未 push だった。アンブレラだけを push するとポインタの先が無くなるので、「やること」2 に対象のサブモジュールを足した。
- 結果の確認は Windows でなく mac で行った（2026-12-26）。
- plan には収集 Lambda のほかに `aws_iam_role_policy.stopper` の更新も出た。README にある既知の表示で中身は同じ。実際に変わったのは収集 Lambda だけ。

## ルール更新ポイント

- 種別を足すときの順序（受け側のデプロイ → クライアントの公開）と、その理由を `infra/skill-tools-telemetry/README.md` の「API」に 1 項足す。

## 作業単位

- [x] handler とテスト — `infra` の `c959c7f`（`windows` ブランチ）。`just test` は 56 件成功
- [x] push と依頼の送信 — 2026-12-23 に送信。依頼の ID: `864e6b46-e222-440a-a5ed-14cd54017b3d`（宛先は端末 `mac`）
- [x] mac の結果の確認 — 2026-12-25 にデプロイ済み。`template` の `event`・`fb` と `skill` の `event` は、どれも 202 で `rejected` は空。適用後の plan は差分なし

## 進め方

- **実行主体**: コードと依頼は Windows のメイン。デプロイと確認は mac のセッション。
