---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-server.md](01-server.md) — サーバーが CLI の版を宣言し、古すぎる CLI を拒否する
- [ ] [02-cli.md](02-cli.md) — CLI が更新を促す
- [ ] [03-release.md](03-release.md) — CLI を公開してからサーバーを反映し、実機で確かめる

# agent-mailbox: 古い CLI に更新を促す 実装プラン - 概要

## 要件

- デプロイしたアプリ（`infra/agent-mailbox`）は全端末で 1 つ、CLI（`tools/agent-mailbox`）は端末ごとに別の版になる。アプリ側に、対応する CLI の版を明示する。
- 端末の CLI がそれより古ければ、CLI を使ったときに、更新が要ることと更新方法を知らせる。
- この機能が入る前の CLI（`main` にある 0.1.0、未公開の 0.2.0）にも効くようにする。

以下、この機能を含む最初の CLI の版を「対応版」と呼ぶ（minor を上げるので 0.3.0 の見込み）。

## 実装ステップ

1. [01-server.md](01-server.md) — 最低版と推奨版の宣言、応答ヘッダー、426 での拒否
2. [02-cli.md](02-cli.md) — 応答の解釈、警告とエラーの表示、更新手順
3. [03-release.md](03-release.md) — 公開・反映・実機確認

Step 1 と 2 は下の「サーバーと CLI の契約」だけを共有し、並行して進められる。Step 3 は両方の完了後。

## サーバーと CLI の契約

| 項目           | 内容                                                                                                                                                                        |
| -------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLI の版の申告 | 今ある `User-Agent: agent-mailbox/<版>`。0.1.0 から送っている                                                                                                               |
| サーバーの宣言 | `/api/device/*` の、トークンと端末名の検査（`_authenticate`）を通った後の応答（エラーも含む）に `X-Agent-Mailbox-Minimum-Cli` と `X-Agent-Mailbox-Recommended-Cli` を付ける |
| 最低版より古い | 依頼の処理に入る前に、426・`cli_outdated` で断る。エラーの `message` に、必要な版と更新方法を入れる                                                                         |
| 推奨版より古い | 通常どおり処理する。比較と警告は CLI が行う                                                                                                                                 |
| 版の形         | `X.Y.Z` の数字だけ。数値の組で比べる                                                                                                                                        |
| 版が読めない   | サーバーは拒否しない（フックの `agent-mailbox-hook`、手での呼び出しなど）。CLI はヘッダーが無い・読めないときは何も出さない                                                 |

## 主要な決定事項

| 決定                                                                                                                | 理由                                                                                                                                                                                                                    |
| ------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| しきい値を「最低版」と「推奨版」の 2 つに分ける                                                                     | 使い続けられる程度の差で作業を止めたくない。一方、警告を出せるのは対応版以降の CLI だけで、それより前の版に知らせる手段は拒否しかない（未知のエラーの `message` はそのまま表示される）                                  |
| 「アプリのバージョン」は、対応する CLI の版で表す。アプリ独自の版番号は作らない                                     | 端末側の判断に要るのは CLI の版だけ。独自の番号を足すと対応表の管理が増える                                                                                                                                             |
| 正本は `infra/agent-mailbox/lambda/versions.py` の定数。環境変数や Terraform の変数にしない                         | 版を上げる理由は API の変更なので、同じコミットに入る。しきい値を戻すのも通常のデプロイで済む                                                                                                                           |
| 推奨版は CLI の最新版に自動で追従させない                                                                           | `tools/` の pre-commit は、フォルダを変えるたびに patch を上げる。追従すると、文書の修正だけで全端末に警告が出る                                                                                                        |
| 本番で最初に使う値は、最低版・推奨版とも対応版。Step 1 では `0.1.0` を入れておき、Step 3 で公開済みの版を見て決める | 版は pre-commit の自動バンプで動くので、先に決め打ちしない（`tool-conventions.md` の規則）。対応版より前の CLI は警告を出せないので、1 回だけ拒否して上げる。以後は推奨版を先に上げ、互換が切れるときだけ最低版を上げる |
| 受信フックは拒否も警告もしない                                                                                      | フックは CLI と別に更新される。401・403 以外の失敗は表示しないので、拒否すると依頼に気づけなくなる                                                                                                                      |
| CLI の自動更新はしない                                                                                              | editable のインストールでは git の pull が要り、ほかの作業中の作業ツリーを変えてしまう                                                                                                                                  |

## 範囲外

- Web UI の端末一覧に、端末ごとの CLI の版を出すこと（DynamoDB への記録が増える）。更新漏れの端末を探す必要が出たら別に行う。
- フック自身の版の管理。

## 変更/新規ファイル一覧

### 新規

- `infra/agent-mailbox/lambda/versions.py`
- `infra/agent-mailbox/tests/test_versions.py`

### 変更

- `infra/agent-mailbox/lambda/handler.py`・`tests/helpers.py`・`README.md`・`AGENTS.md`
- `tools/agent-mailbox/agent_mailbox/client.py`・`cli.py`、`tests/test_cli.py`、`pyproject.toml`、`README.md`
- `tools/_plugin/my-tools/skills/agent-mailbox-cli/SKILL.md`、`tools/_plugin/my-tools/skills/CATALOG.md`（生成物）
- `docs/integrations/cli-tools.md`、`uv.lock`（アンブレラ）

## ルール更新ポイント

- `infra/agent-mailbox/AGENTS.md`（Step 1）: 最低版・推奨版を上げる条件と順番
- `tools/agent-mailbox/README.md`（Step 2）: 更新手順と、版を minor で上げる条件

## 進め方

- **TODO化**: 各ステップを 1 項目にする。コミットは Step 1 が `infra`、Step 2 が `tools`、最後にアンブレラのポインタと `uv.lock`。
- 実行に着手する直前に `uv run plans/snapshot_plan.py plans/agent-mailbox-cli-version` で初版を凍結する。
