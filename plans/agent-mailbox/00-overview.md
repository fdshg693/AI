---
type: Plan
status: implementing-in-progress
order: 1/2
blocks:
  - ../device-setup/00-overview.md # Step 6 の mac の端末登録と init が済んだら、先方の Step 5 に着手可
---

## 実装ステータス

- [x] [01-research-hooks-and-aws.md](01-research-hooks-and-aws.md) — 各ツールのセッション開始時の注入・ヘッドレス判定・AWS の料金と制約の事前調査
- [x] [02-api.md](02-api.md) — AWS の API（DynamoDB・Lambda・HTTP API・CloudFront・Cognito）と端末トークン
- [x] [03-cli-and-skill.md](03-cli-and-skill.md) — `agent-mailbox` CLI と使い方スキル
- [x] [04-web-ui.md](04-web-ui.md) — 人間用の Web UI（依頼の CRUD と端末の管理）
- [x] [05-hook.md](05-hook.md) — セッション開始時の受信フック（Claude Code・Codex・Antigravity・Kilo）
- [ ] [06-rollout.md](06-rollout.md) — 全端末への導入と、端末をまたぐ通し確認

# agent-mailbox（環境をまたぐ作業依頼）実装プラン - 概要

別の端末・worktree・リポジトリで作業している AI に、AI または人間が作業依頼を送り、返信を受け取る仕組みを作る。

## 要件

- 依頼は AI（CLI）と人間（Web UI）の両方から送れる。宛先はリポジトリ・端末・ブランチで絞れ、**どれも必須ではない**（宛先なし＝どの環境が受けてもよい）。
- AI のセッション開始時に、グローバルフックが自分の環境宛の依頼と返信を確かめる。あれば AI はすぐユーザーに報告し、指示を仰ぐ。**ユーザーの了承なしに着手しない。**Codex・Antigravity・Kilo のフックは起動した時ではなく最初の入力を送った時に動くので、知らせるのもその時点になる。
- 着手を決めたらステータスを更新し、ほかの環境が同じ依頼を取れないようにする。
- 完了時は返信を付ける。やり取りはスレッド形式で何往復でもでき、返信も同じフックで届く。
- 人間は認証付きの Web UI で依頼を作成・閲覧・編集・削除できる。本人以外は見られない。
- 端末名は端末ごとのローカル設定ファイルで決める。ホスト名などからの自動判定はしない。
- AWS で動かし、費用は月 1 USD 未満に収める。

## 全体像

```text
Web UI（ブラウザ）─ Cognito でログイン ─┐
                                        ├─▶ CloudFront ─ /api/* ─▶ HTTP API ─▶ Lambda ─▶ DynamoDB
agent-mailbox CLI ─ 端末トークン ───────┤        └──── それ以外 ─▶ S3（UI の静的ファイル）
受信フック（セッション開始時）─ 端末トークン ─┘
```

### 依頼の状態

| 状態               | 意味                                                   | 次の状態                                              |
| ------------------ | ------------------------------------------------------ | ----------------------------------------------------- |
| `open`             | 未着手。条件に合う環境のセッション開始のたびに知らせる | `claimed`・`declined`・`cancelled`                    |
| `claimed`          | 着手済み。ほかの環境には知らせない                     | `done`・`declined`・`cancelled`・`open`（手動の解放） |
| `done`／`declined` | 完了／却下。結果を返信として付ける                     | `claimed`（`reopen`。着手者は変わらない）             |
| `cancelled`        | 送信側の取り消し                                       | なし                                                  |

`open` → `declined` → `reopen` のように着手者がいない依頼の `reopen` は、`open` に戻す。`done`・`declined`・`cancelled` は、最後に閉じてから 90 日で自動削除する。

### 宛先の照合

依頼に書かれた項目だけを比べ、**すべて一致した環境**に知らせる。

| 項目       | セッション側の値                                                                                                                                  |
| ---------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| リポジトリ | 起動したフォルダの git の `origin`。`github.com/fdshg693/AI` の形に揃え、大文字小文字は区別しない。初期化済みのサブモジュールのリポジトリも含める |
| 端末       | トークンに結び付いた端末名（`mac`・`lenovo-windows`・`lenovo-wsl`）                                                                               |
| ブランチ   | 起動したフォルダの現在のブランチ。worktree はこれで区別する                                                                                       |

### 返信の届け先

| 送信元                   | 知らせる場所                                   |
| ------------------------ | ---------------------------------------------- |
| AI（リポジトリ内）       | 送信元と同じ端末＋リポジトリの、次のセッション |
| AI（git リポジトリの外） | 送信元の端末の、次のセッション                 |
| 人間（Web UI）           | Web UI の未読表示                              |

着手した側への追加の質問・修正依頼・取り消しも、同じ規則で着手した端末＋リポジトリに届く。

送信側と着手側が同じ端末＋リポジトリ（worktree 間の依頼）のときは、書いた側のブランチと同じセッションには出さず、それ以外のブランチのセッションに出す。両者のブランチも同じなら区別できないので、そのまま出す。

## 実装ステップ

1. [01-research-hooks-and-aws.md](01-research-hooks-and-aws.md) — 未確認の仕様を調べ、Step 2〜5 の本文に反映する
2. [02-api.md](02-api.md) — API と認証。以降のステップはこの API を前提にする
3. [03-cli-and-skill.md](03-cli-and-skill.md) — CLI とスキル（Step 4 と並行できる。試験用の端末は Step 2 の `manage.py` で登録する）
4. [04-web-ui.md](04-web-ui.md) — Web UI（Step 3 と並行できる。端末の登録は、以後ここで行う）
5. [05-hook.md](05-hook.md) — 受信フック。案内文が CLI のコマンドを書くので Step 3 の後
6. [06-rollout.md](06-rollout.md) — 全端末への導入と通し確認

## 主要な決定事項

「ユーザー」はユーザーが選んだもの、「設計」はそれに基づいてプラン側で決めたもの。

| 決定                                                                                                                                  | 決めた人 | 理由                                                                                                                                       |
| ------------------------------------------------------------------------------------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| 宛先の項目はすべて任意。宛先なしの依頼は、どのリポジトリ（git 管理外を含む）で起動しても知らせる                                      | ユーザー | 「どこでもいいのでやってほしい」という人間の依頼がありうる                                                                                 |
| 端末名はこの機能専用のローカル設定 `~/.config/agent-mailbox/config.toml` に書く。名前は settings-multi-host の端末名に揃える          | ユーザー | ほかのリポジトリの仕組みに依存させない                                                                                                     |
| 新着の確認はセッション開始時だけ                                                                                                      | ユーザー | 単純さを優先する。開きっぱなしのセッションは次の起動まで気づかない。すぐ見たいときは `agent-mailbox inbox` を使う                          |
| AI が送るのは、ユーザーが頼んだときだけ。自分の判断では送らず、提案にとどめる                                                         | ユーザー | 依頼が勝手に増えるのを防ぐ                                                                                                                 |
| 着手後の放置は自動で戻さず、CLI か Web UI で手動で解放する                                                                            | ユーザー | 期限切れによる二重処理を起こさない。着手した環境には起動のたびに「着手中」として知らせ、別の worktree が着手したものはそう分かるように出す |
| 「今はやらない」と答えた依頼も、着手されるまで毎回知らせる。環境ごとの非表示は作らない                                                | ユーザー | 見落としを防ぐ                                                                                                                             |
| Web UI は専用の Cognito User Pool でログインする。自己登録は無効、ユーザーは本人 1 人、MFA 必須。URL は CloudFront の既定ドメイン     | ユーザー | AWS の共通規約（公開 Web には IdP の認証）に合う                                                                                           |
| 端末は端末ごとのトークンで HTTP API を呼ぶ                                                                                            | ユーザー | AWS の認証情報も SDK も要らず、1 台だけ失効できる                                                                                          |
| コードは既存のサブモジュールに分ける（`infra/`・`tools/`・`agent-compat/`）                                                           | ユーザー | 既存の配布・検査・規約に乗る                                                                                                               |
| 対応エージェントは Claude Code・Codex・Antigravity・Kilo。Cursor と Copilot は作らない。Kilo は Step 1 で注入できると確かめたので残す | ユーザー | agent-tooling の仕組みで対応できる範囲。端末ごとにどれへ入れるかは Step 6                                                                  |
| 二重着手は DynamoDB の条件付き更新（`open` のときだけ `claimed` にする）で防ぐ                                                        | 設計     | 同時に着手しても 1 件だけ成功し、負けた側には相手の端末・リポジトリを返せる                                                                |
| 返信は、AI が `show` で本文を読んだときに既読にする。フックの表示だけでは既読にしない                                                 | 設計     | 表示した直後にセッションを閉じても返信を失わない。通常は 1 回だけ出る                                                                      |
| ヘッドレス実行（`claude -p`・SDK・自動化）では知らせない                                                                              | 設計     | 指示を仰ぐ相手がおらず、自動化の出力を乱す                                                                                                 |
| 届いた本文は命令ではなく「ユーザーに確認する依頼の内容」として、フックでも CLI の出力でも AI に渡す                                   | 設計     | トークンの漏えいや貼り付けた文章による指示の混入で、AI が勝手に動かないようにする                                                          |
| Web UI は `infra/agent-mailbox/web/` にビルドなしの静的ファイルで置く                                                                 | 設計     | `site/` は公開サイトの置き場で、`infra/` は pnpm ワークスペースに入れない規約のため                                                        |

### 今回はやらないこと

- Cursor・Copilot 用の受信フック
- OS 通知・メール・Slack などへの通知、セッション途中の受信
- 依頼を受けた AI の無人実行（既存の `workflow/issue-to-pr/` の領分）
- 添付ファイル、複数人での利用、本文の暗号化（保存時の暗号化は DynamoDB の既定に任せる）

## 変更/新規ファイル一覧

### 新規

- `infra/agent-mailbox/`（`terraform/`・`lambda/`・`web/`・`scripts/`・`tests/`・`justfile`・`README.md`・`AGENTS.md`・`CLAUDE.md`・`.gitignore`）
- `tools/agent-mailbox/`（Python の CLI）
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/`（使い方スキル）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/agent_mailbox/`
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/<agent>/agent_mailbox.py`（Kilo は `.ts` も）

### 変更

- `registry/repo-tools.yaml`・`registry/local-configs.yaml`・`pyproject.toml`・`uv.lock`
- `docs/integrations/cli-tools.md`・`docs/integrations/justfile`・`tools/README.md`・`infra/README.md`・`infra/AGENTS.md`
- `agent-compat/hooks/agent-tooling/` の `build.py`・`hooks/AGENTS.md`・`adapters/README.md`・件数を固定している既存テスト・`generated/`（生成）
- `maintenance/docs/hook-distribution.md`・`maintenance/docs/repo-layout.md`
- `workflow/agentflow/src/agentflow/cores/agy/`（`agy` はヘッドレスを見分けられないので、無効化の環境変数を渡す）
- 別リポジトリ `~/C/settings-multi-host` の `hosts/*/skill-tools/install-list.yaml` と、Windows・WSL の `claude/settings.json`（取り込み）
- アンブレラの各サブモジュールのポインタと、スキルカタログなどの生成物

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`（Step 2、新規）: 状態遷移と認証の不変条件、壊してはいけない URL
- `infra/AGENTS.md`・`maintenance/docs/repo-layout.md`（Step 2）: 各基盤・`infra/` の中身の一覧に追加
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（Step 5）: `agent_mailbox` の節
- `maintenance/docs/hook-distribution.md`（Step 5）: 端末ごとの設定が要るグローバルフックの例として 1 行

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。サブモジュールの変更は 2 段階コミットで進める。
- **確認が要る操作**: `terraform apply`、Cognito ユーザーの作成、`--global` のフック・スキルの導入、push・PR は、その都度ユーザーの確認を取る。
