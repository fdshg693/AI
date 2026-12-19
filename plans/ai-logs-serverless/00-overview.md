---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-otlp-json.md](01-research-otlp-json.md) — 各クライアントが送る JSON の実物、Loki の行との対応、料金の事前調査
- [x] [02-ingest.md](02-ingest.md) — 受信 Lambda と S3 バケット（Terraform）
- [x] [03-reader.md](03-reader.md) — S3 のログを手元で検索・閲覧するスクリプト
- [ ] [04-client-switch.md](04-client-switch.md) — 送信設定の切り替えと、最初の 1 台での確認
- [ ] [05-cutover-and-retire.md](05-cutover-and-retire.md) — 全端末の切り替え、過去ログの移設、VM の廃止

# ai-logs のサーバーレス移行 実装プラン - 概要

Claude Code・Codex CLI の OpenTelemetry ログの受け口を、さくらのクラウドの VM（Caddy・Collector・Loki・Grafana）から、AWS の Lambda と S3 に移す。

## 要件

- 各端末が送る OTLP ログを Lambda が受け、S3 に保存する。常時稼働のサーバーを持たない。
- 保存したログを、手元のコマンドで期間・サービス・属性・正規表現から検索できる。VM 時代の過去ログも同じコマンドで引ける。
- 移行中にログを失わない。全端末の切り替えを確かめてから VM を廃止する。
- 受け口は TLS とトークン認証を必須にし、悪用されても費用に上限がある。
- Grafana の画面は引き継がない（2026-12-20 にユーザーが了承）。

## 全体像

```text
[Claude Code] ─┐ OTLP/HTTP（JSON）+ Bearer
[Codex CLI]  ──┴─▶ Lambda Function URL ─▶ 受信 Lambda ─▶ S3  otlp/yyyy/mm/dd/<sha256>.json.gz
                                             ▲                 archive/yyyy/mm/dd.jsonl.gz（VM 時代の分）
                  AWS Budgets ─▶ SNS ─▶ 停止用 Lambda              │
                                                                  ▼
                                     手元: just logs / search / pull / list（temp/ にキャッシュ）
```

## 今わかっていること（2026-12-20 に更新）

| 事実                                                                                                                                                                                                   | 出どころ                                         |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------ |
| 直近 30 日で約 6 万イベント・約 1.4 万リクエスト。多い日は約 8,000 イベント・約 2,000 リクエストで、5 秒間に最大 44 セッションが重なる。費用は月 0.1 USD 前後                                          | [Step 1 の結果](progress/01-research-results.md) |
| Claude Code は 429・503・接続不可のとき同じ本文を再送する。**Codex は再送せず、その分のログが失われる**                                                                                                | 同上                                             |
| Codex の `tool_result` には、コマンドの引数と出力の本文が載る                                                                                                                                          | 同上                                             |
| Claude Code は `http/json` に対応。ログは 5 秒ごとにまとめて送り、終了時の待ちは既定 2 秒（`CLAUDE_CODE_OTEL_SHUTDOWN_TIMEOUT_MS`）                                                                    | Claude Code 公式ドキュメント                     |
| Codex の `otlp-http` は `protocol = "binary" \| "json"`                                                                                                                                                | Codex 公式ドキュメント                           |
| Function URL のリクエストは 6 MB まで。同時実行 1 につき最大 10 リクエスト/秒                                                                                                                          | AWS 公式ドキュメント                             |
| `mac` には VM・Azure アーカイブの `terraform.tfvars` と `terraform.tfstate` と、VM の SSH 鍵が無い。`.env` の 4 つの値と、`~/.claude/settings.json` の送信設定は入っている（管理者設定は使っていない） | `infra/ai-logs/` の実ファイル                    |
| `skill-tools doctor` は送信先のポートを 4318 と照合している                                                                                                                                            | `registry/device-setup.yaml`                     |

## 実装ステップ

1. [01-research-otlp-json.md](01-research-otlp-json.md) — 実物の JSON を採り、保存形式と変換規則を確定する。
2. [02-ingest.md](02-ingest.md) — 受け口と保存先を作る。ここまでは既存の端末に影響しない。
3. [03-reader.md](03-reader.md) — 読む側を作る。Step 2 と並行して進めてよい（触るファイルは `justfile` 以外重ならない）。
4. [04-client-switch.md](04-client-switch.md) — 送信設定を新しい受け口に変え、`mac` で通しで確かめる。
5. [05-cutover-and-retire.md](05-cutover-and-retire.md) — 残りの端末を切り替え、過去ログを S3 に移し、VM を消す。

## 主要な決定事項

| 決定                                                                                                                                   | 理由                                                                                           |
| -------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| クライアントは JSON（`http/json`・Codex は `json`）で送る                                                                              | protobuf の復号ライブラリを Lambda に同梱せずに済み、標準ライブラリと boto3 だけで書ける       |
| Lambda は受け取った JSON を加工せず gzip で保存し、変換は読むときに手元で行う                                                          | 元データが残るので、変換の誤りを後から直せる。Lambda も短く保てる                              |
| キーは `otlp/<受信日 UTC>/<本文の sha256>.json.gz`                                                                                     | 同じ本文の再送が同じキーになり、重複が増えない                                                 |
| 日次のまとめ処理は作らない                                                                                                             | 1 日数百オブジェクトで、手元のキャッシュがあれば足りる。遅くなったら足す                       |
| 受け口は Lambda Function URL（認証 `NONE`）にし、Lambda がトークンを照合する                                                           | API Gateway が不要。OTLP の送信側は AWS の署名を付けられない                                   |
| トークンは作り直し、AWS 側には sha256 だけを置く                                                                                       | Terraform の state と Lambda の設定に平文を残さない。旧トークンは VM と一緒に失効させる        |
| 置き場所は `infra/ai-logs/` のまま                                                                                                     | 目的は同じで、文書・`registry/`・端末側の手順の参照先を変えずに済む                            |
| VM 時代の過去ログは S3 の `archive/` に写す                                                                                            | 検索が 1 か所で済む。写して照合できたら、Azure 側は待たずに消す（2026-12-20 にユーザーが決定） |
| 新しい送信先は `.env` の別のキー（`INGEST_ENDPOINT`・`INGEST_TOKEN`）に置き、VM 用の `SERVER_IP`・`OTLP_AUTH_TOKEN` は Step 5 まで残す | `.env` は git に無いので、上書きすると VM 宛てに戻せない                                       |
| 移行中は VM と S3 を並行稼働させ、1 端末の送信先は常に 1 つにする                                                                      | 二重送信の仕組みが要らない。戻す手順は Step 4                                                  |

## 変更/新規ファイル一覧

### 新規（`infra/ai-logs/`）

- `lambda/handler.py`、`lambda/stopper.py`
- `terraform/ingest/`（`backend.tf`・`backend/prod.hcl`・`provider.tf`・`main.tf`・`budget.tf`・`variables.tf`・`outputs.tf`・`terraform.tfvars.example`・`.terraform.lock.hcl`）
- `scripts/manage.py`、`scripts/logs.py`、`scripts/import_archive.py`（移設の 1 回だけ使い、終わったら消す）
- `tests/test_handler.py`、`tests/test_stopper.py`、`tests/test_manage.py`、`tests/test_logs.py`、`tests/conftest.py`（`tests/fixtures/` は Step 1 で作成済み）

### 変更

- `infra/ai-logs/`: `justfile`、`.env.example`、`.gitignore`、`README.md`、`references.md`、`docs/client-setup.md`、`docs/telemetry-data.md`、`scripts/client_env.py`、`scripts/verify_client.sh`、`tests/test_client_env.py`
- `infra/README.md`、`infra/agent-log-archive/`・`infra/azure-speech/` の ai-logs への言及
- アンブレラ: `.vscode/settings.example.jsonc`、`registry/device-setup.yaml`、`registry/local-configs.yaml`、`docs/integrations/device-setup.md`（表は生成、引き渡し文は手で直す）
- skills: `skills/plugins/cc-knowledge/skills/claude-code-debugging/` の `README.md`・`otel-reference.md`・`scripts/query_otel_logs.py`（ai-logs との比較の記述）と `SKILL.md`（版の更新）

### 削除（Step 5。Azure を読むものは Azure の廃止後）

- `infra/ai-logs/`: `docker/`、VM 用の `terraform/*.tf` と関連ファイル、`terraform/archive/`、`scripts/fetch_logs.py`、`scripts/verify_pipeline.sh`、`scripts/archive_azure.sh`

## ルール更新ポイント

- `registry/device-setup.yaml`（Step 4）: `ai-logs-claude`・`ai-logs-codex` の期待値
- `registry/local-configs.yaml`（Step 2 で追加、Step 5 で旧分を削除）: `terraform.tfvars` の宣言
- `infra/AGENTS.md` は変えない。AWS の共通規約と「端末側の設定」節の規約に、そのまま従う

## 進め方

- **TODO化**: 各ステップを 1 TODO にし、ステップ内は各ファイルの「進め方」に従って分ける。
- **ユーザーの確認が要る操作**: `terraform apply`（Step 2）、ほかの端末の設定変更（Step 5）、VM の削除（Step 5）。それぞれ直前に確認を取る。Azure の削除は、照合がすべて合えば了承済み。
- **コミット**: `infra/`・`skills/` の変更はサブモジュールの中でコミットしてから、アンブレラでポインタを更新する。
