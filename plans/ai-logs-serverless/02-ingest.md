---
type: Plan Step
status: implementing-done
---

# Step 2: 受信 Lambda と S3 バケット

## やること

OTLP/HTTP の `POST /v1/logs` を受けて S3 に保存する Lambda、バケット、費用の上限を Terraform で作り、合成データで確かめる。

## 読むべきファイル・実行推奨Grep

**そのまま手本にするため（優先度: 高）**

- 読む: `infra/skill-tools-telemetry/terraform/*.tf` — Function URL・予約同時実行・ログの保持・Budgets による自動停止の書き方
- 読む: `infra/skill-tools-telemetry/lambda/handler.py`・`stopper.py` — 断る順序、本文の復号、ログに内容を書かない方針
- 読む: `infra/skill-tools-telemetry/scripts/manage.py`・`justfile` — 共有 state への接続と、削除を含む plan を拒む `apply`

**規約を確認するため（優先度: 高）**

- 読む: `infra/AGENTS.md`、`temp/aws-conventions/` の `README.md`・`tagging.md`・`state_backend.md` — タグ、state の置き場所、書いてはいけない値

**仕様を確認するため（優先度: 中）**

- 読む: [OTLP の仕様](https://opentelemetry.io/docs/specs/otlp/) の OTLP/HTTP の節 — 応答の形と、再送してよい状態コード
- 読む: [Function URL の呼び出し形式](https://docs.aws.amazon.com/lambda/latest/dg/urls-invocation.html)

## 触るファイル

### 新規（`infra/ai-logs/`）

- `lambda/handler.py` — 受信と保存
- `lambda/stopper.py` — 予算超過時の停止（skill-tools-telemetry のものを写す）
- `terraform/ingest/` — 概要の一覧のとおり
- `scripts/manage.py` — `init`・`plan`・`apply` と、トークンの発行
- `tests/test_handler.py`・`tests/test_stopper.py`・`tests/test_manage.py`・`tests/conftest.py`（import 時に要る環境変数を与える）。入力には Step 1 の `tests/fixtures/*.otlp.json` を使う

### 変更

- `infra/ai-logs/justfile` — `ingest-init`・`ingest-plan`・`ingest-apply`・`ingest-token`・`verify-ingest` を足す。`test` に boto3 を足す
- `infra/ai-logs/.env.example`・`.gitignore` — 新しいキー（`INGEST_ENDPOINT`・`INGEST_TOKEN`）と、`terraform/ingest/` の `*.tfvars`・`*.tfstate*`・`.terraform/` の除外。**今の除外は `terraform/` 直下にしか効かない**。`tfvars` を作る前に直し、`git check-ignore` で確かめる
- `registry/local-configs.yaml`・`registry/device-setup.yaml` — `terraform/ingest/terraform.tfvars` の宣言と、端末ごとの設定が要らない理由

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                                                                                                                                     | 理由                                                                                                                                                                                                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 断る順序は、パス（404）→ メソッド（405）→ トークン（401）→ 形式（415）→ 大きさ（413）→ JSON の形（400）                                                                                                                        | 認証前の処理を最小にする。OTLP では 4xx は再送されないので、壊れた本文が繰り返し届かない                                                                                                                                                                                                                    |
| S3 への保存に失敗したら、Lambda の中で短く再試行し、それでもだめなら 503 を返す。500 は使わない                                                                                                                                | OTLP/HTTP で再送の対象になるのは 429・502・503・504 だけ。Claude Code は 503 で再送するが、Codex は再送しないので、一時的な失敗は Lambda の中で吸収する                                                                                                                                                     |
| 成功は 200 と `{}`。S3 に書き終えてから返す                                                                                                                                                                                    | 先に返すと、保存に失敗したログが失われる                                                                                                                                                                                                                                                                    |
| 本文は `resourceLogs` が配列であることだけを確かめ、受け取ったバイト列のまま gzip にする（ヘッダ時刻は 0）                                                                                                                     | 中身を解釈しない。同じ本文なら同じオブジェクトになる                                                                                                                                                                                                                                                        |
| 圧縮された本文は 415 で断る                                                                                                                                                                                                    | Step 1 で、両クライアントとも圧縮せずに送ることを確かめた。使わない処理を足さない                                                                                                                                                                                                                           |
| トークンは sha256 の一覧（Terraform 変数）と定数時間で照合する                                                                                                                                                                 | 一覧にしておくと、新旧を一時的に両方通して入れ替えられる                                                                                                                                                                                                                                                    |
| `ingest-token` は乱数でトークンを作り、平文は `.env` の `INGEST_TOKEN` に、sha256 は `terraform.tfvars` に書く。画面には出さず、VM 用のキーには触れない                                                                        | 平文が端末の履歴・state・AI の会話に残らない。切り替えまで VM 宛ての送信と確認を動かし続けられる                                                                                                                                                                                                            |
| `ingest-apply` は成功後に、URL を `.env` の `INGEST_ENDPOINT` に書く                                                                                                                                                           | 手で写さずに済む。手本の `manage.py` には無い処理なので足す                                                                                                                                                                                                                                                 |
| 予約同時実行は 5（最大 50 リクエスト/秒）、本文の上限は 2 MB、予算は月 1 USD で自動停止                                                                                                                                        | Codex は 429 を受けても再送せず、ログが失われる（Step 1）。過去には 5 秒間に 44 セッションが重なったことがあり、コールドスタートと重なると 2 では足りないおそれがある。本文の実測は最大 54 KB だが、OpenTelemetry の既定で 1 回 512 件までまとまり、1 件 1.7〜3 KB なら 1 MB を超えうる。413 は再送されない |
| 1 日の書き込み上限は付けない                                                                                                                                                                                                   | 手本で付けているのは、キーが公開だから。こちらのトークンは秘密で、無い相手は S3 に書けない。トークン無しの連打だけなら、手本の試算（同時実行 2 で月約 19 USD）を 5 に換算して月約 48 USD が上限                                                                                                             |
| トークンが漏れたときの最悪時は、書き込みが 1 日約 430 万回（約 20 USD）・最大約 8.6 TB。予算の反映は 1 日最大 3 回なので、止まるまで 1 日程度かかりうる。気づいたら sha256 を一覧から外して apply し、不審なオブジェクトを消す | 受け入れるリスク。README にも対処として書く                                                                                                                                                                                                                                                                 |
| 自動停止からの再開は `ingest-plan` → `ingest-apply`。通知は月 1 回だけなので、月の途中で再開すると、その月はもう自動で止まらない。停止中のログは失われる                                                                       | Budgets の仕様。README に書く                                                                                                                                                                                                                                                                               |
| 受信 Lambda の S3 権限は `otlp/*` への `PutObject` だけ                                                                                                                                                                        | 受け口が破られても、ログを読まれず、削除もされない。同じキーへの上書きはできるので、書き込みは「キーが無いときだけ」の条件付きにし、既にあれば成功として扱う                                                                                                                                                |
| バケットは公開ブロック、SSE-S3、TLS 以外の拒否、`prevent_destroy`。S3 標準のまま、期限切れは付けない                                                                                                                           | ログにメールアドレスと組織 ID が載る。小さなオブジェクトが多く、低頻度アクセス層は割高になる                                                                                                                                                                                                                |
| Function URL と関数にも `prevent_destroy` を付ける                                                                                                                                                                             | 作り直すと URL が変わり、全端末の設定がやり直しになる                                                                                                                                                                                                                                                       |
| `RepoPath` は `AI-infra/ai-logs`、state の key は `AI-infra/ai-logs/prod/terraform.tfstate`                                                                                                                                    | 共通規約                                                                                                                                                                                                                                                                                                    |
| `terraform/` 直下の VM 用ルートとは別のルートにする                                                                                                                                                                            | 既存の `just tf-destroy` が新しい受け口に触れない                                                                                                                                                                                                                                                           |
| バケット名・URL・アカウント ID を、文書・コミットメッセージに書かない                                                                                                                                                          | 共通規約。URL は `.env` にだけ置く                                                                                                                                                                                                                                                                          |
| Lambda のログには件数・大きさ・例外の型だけを書き、本文とヘッダを書かない                                                                                                                                                      | ログの二重保存と、トークンの漏えいを防ぐ                                                                                                                                                                                                                                                                    |

**確認すること（apply の後）**

- 正しいトークンで 200 になり、S3 にオブジェクトが 1 つできる。同じ本文を 2 回送っても増えない
- トークン無し・誤りで 401、`/v1/metrics` で 404 になる
- 10 分以上あけた最初の 1 回（コールドスタート）の応答時間を測り、Step 4 に書く

## 実行中に判明した変更

- Step 1（2026-12-20）: 予約同時実行を 2 → 5、本文の上限を 1 → 2 MB、S3 の失敗時に Lambda の中で再試行、最悪時の費用を再計算。
- Step 2（2026-12-20）: 動作確認は `just verify-ingest`（`scripts/manage.py verify`）にした。合成ログ（`service.name=ai-logs-verify`）が実行のたびに S3 に 1 件残る。
- Step 2: URL とバケット名は Terraform の output で `sensitive` にし、`apply` の画面に URL が出ないようにした。読むときは `terraform output -raw` を使う（バケットは `logs_bucket`）。

## 実施結果

2026-12-20 に apply した（18 件追加、直後の plan は差分なし）。

- 正しいトークンで 200、トークン無し・誤りで 401、`/v1/metrics` で 404。同じ本文を 2 回送っても S3 のオブジェクトは 1 つ。
- 予約後の予約なしの同時実行枠は 978。Lambda のログには件数と大きさだけが出ている。
- 初回の応答時間: 11 分あけて 1.17 秒、続けて送ると 0.17 秒（`mac` から各 1 回）。
- 予算超過による自動停止は、実環境では発火させていない（停止用 Lambda の単体テストだけ）。

## ルール更新ポイント

- `registry/local-configs.yaml`: `infra/ai-logs/terraform/ingest/terraform.tfvars` を足す
- `registry/device-setup.yaml`: 同じパスを「基盤を作る・変える人だけが使う」一覧に足す

## 進め方

- **実行主体**: メインエージェント。`apply` は plan をユーザーに見せ、確認を取ってから実行する。
- **TODO化**: 「Lambda とテスト」「Terraform と manage.py」「apply と動作確認」の 3 項目。
