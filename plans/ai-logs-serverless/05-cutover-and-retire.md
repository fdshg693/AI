---
type: Plan Step
---

# Step 5: 全端末の切り替え、過去ログの移設、VM の廃止

## やること

残りの端末を新しい受け口に切り替え、VM 時代の過去ログを S3 に写して照合し、VM と Azure のアーカイブ、古いコードと文書を片付ける。

## 現在の状況（2026-12-23）

| 実行順 | 状況                                                                                                                                                                                                                               |
| ------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1      | 済み。`lenovo-windows`（`settings.json`、Codex 無し）は 2026-12-21 23:58 JST、`lenovo-wsl`（管理者設定、Codex あり）は 2026-12-22 00:03 JST に開き直した。両端末のセッションと `codex_exec` が S3 に届いたことを `mac` で確認      |
| 2      | ユーザーの判断で省略（1 の S3 到達確認で十分とした）。VM に最後に送られた日は 2026-12-21（UTC）                                                                                                                                    |
| 3・4   | 済み（2026-12-22）。2026-07-20〜12-21（UTC）の 155 日・130,438 行を写し、`just archive-import` が `every date matches` で終了。12-21 のアーカイブ 4,827 行がすべて `just search` で引けた。VM に届いた最後のログは 12-21 23:57 JST |
| 5・7   | 済み（2026-12-22 14:35 JST、`lenovo-windows`）。VM 2 件と Azure 3 件を destroy し、残りが無いことを API と管理画面で確認。詳細は `agent-mailbox show 4de6ca13-eb95-40d8-993d-5cb264051004`                                         |
| 6      | 済み（2026-12-23、`mac`）。7 の後のコード削除も一緒に行った。結果は [progress/05-cleanup.md](progress/05-cleanup.md)                                                                                                               |
| 残り   | 各端末に残る使わないファイルの削除（下の「残っている作業」）                                                                                                                                                                       |

### 残っている作業

ファイルを消す前に、その端末のユーザーの確認を取る。

- `lenovo-windows`（`agent-mailbox` の依頼 `ce1093fc-06a8-4f30-a44e-7597e34c397f` で依頼済み。次の行の `.env` の旧キーも含む）: `infra/ai-logs/terraform/` と `terraform/archive/` の `terraform.tfstate`（`.backup` を含む）・`terraform.tfvars`・`.terraform/`、VM の SSH 鍵。`terraform/ingest/` には触れない
- `lenovo-windows`・`lenovo-wsl`（`mac` は 2026-12-23 に済み。`.bak` は上の依頼に含めていない）: `.env` の `SERVER_IP`・`OTLP_AUTH_TOKEN`・`AZURE_STORAGE_*`、`~/.claude/settings.json.ai-logs.bak`・`~/.codex/config.toml.ai-logs.bak`（あれば）
- 消し終えたら、`infra/ai-logs/.gitignore` の VM・Azure 用の行と、README の「既知の注意点」のその説明を消す

## 実行中に判明した変更

- `.gitignore` の VM・Azure 用の行は残した。先に消すと、`lenovo-windows` に残る鍵入りの state が未追跡ファイルとして見え、公開リポジトリに入りうる。
- 書き出し済みの日は 1〜3 を待たずに移せるので、4 を先に始めた。`just archive-import`（`scripts/import_archive.py`）は繰り返し実行でき、S3 に無い日だけを写して全日付を照合する。
- 2026-12-24: 端末の切り替えと、状態ファイルの所在の問い合わせに、どちらも `agent-mailbox` で返信が届いていた。内容を「決定事項」に反映した。

## 読むべきファイル・実行推奨Grep

**廃止の手順を確認するため（優先度: 高）**

- 読む: `infra/ai-logs/terraform/main.tf`・`terraform/archive/main.tf` — 消える対象と `prevent_destroy`
- 読む: `infra/ai-logs/docker/archive-exporter/archive_logs.py` の `export`・`backfill` — 最終日の書き出し方と、`_status` の件数

**参照の消し漏れを防ぐため（優先度: 中）**

- Grep: `ai-logs` を `registry`・`docs`・`maintenance`・`skills/plugins` で
- Grep: `Loki|Grafana|Caddy|さくら|SERVER_IP|archive-` を `infra` で

## 触るファイル

### 新規

- `infra/ai-logs/scripts/import_archive.py` — Azure の日次 JSONL を S3 の `archive/` に写して照合する。Azure の廃止後に消す

### 変更

- `infra/ai-logs/README.md`・`references.md`・`docs/client-setup.md`・`docs/telemetry-data.md` — 新しい構成に書き直す。VM の運用記録は残さず、要る教訓だけを残す
- `infra/ai-logs/justfile` — VM・Loki・Azure のレシピを消し、`logs-s3` を `logs` に改名する。Azure のレシピは実行順 7 の後
- `infra/ai-logs/.env.example` — VM 用のキーを消す。Azure のキーは実行順 7 の後
- `infra/agent-log-archive/`（`README.md`・`terraform/`）・`infra/azure-speech/terraform/provider.tf` — 消える Loki や `terraform/archive` への言及
- `infra/README.md` — ai-logs の説明。agent-log-archive との違い（利用イベントか、会話の全文か）も一言で書く
- `registry/local-configs.yaml`・`registry/device-setup.yaml` — VM・Azure の `terraform.tfvars` を消す
- `docs/integrations/device-setup.md` — 生成し直し、引き渡し文の ai-logs の項も直す
- `skills/plugins/cc-knowledge/skills/claude-code-debugging/` — `README.md`・`otel-reference.md`・`scripts/query_otel_logs.py` の ai-logs との比較を今の構成に直す。`SKILL.md` の `meta.version` を上げる

### 削除

- 実行順 6: `infra/ai-logs/` の `docker/`（`archive-exporter/` を除く）、VM 用の `terraform/` 直下のファイル、`scripts/fetch_logs.py`・`verify_pipeline.sh`・`archive_azure.sh`
- 実行順 7 の後: `docker/archive-exporter/`、`terraform/archive/`、`scripts/import_archive.py`

## 実行順

1. **端末の切り替え**: `.env` を移し、`env-install`（必要なら `managed`）と `codex-install` を実行し、開いているセッションを開き直す。Codex を使う端末では `codex app-server daemon restart` も実行する（`mac` は済み）。Windows と WSL は別々に確かめる。各端末で `skill-tools doctor` を通す。
2. **VM に届かなくなったことの確認**: 最後の端末を切り替えた翌日以降、VM の Loki に丸 1 日（UTC）新しいログが無いことを確かめる。SSH 鍵の無い端末では、その日の分を `just archive-pull` し、行数が 0 であることで確かめる（`archive-list` は件数を出さない）。
3. **最終日の書き出し**: VM の日次書き出しが最後のログの日まで済み、`just archive-list` で日付と `_status` がそろっていることを確かめる。欠けた日の書き出し直しには SSH 鍵が要り、Loki の保持は 14 日なので、その間に済ませる。
4. **過去ログの移設**: 3 の後に `just archive-import` をもう一度実行し、`every date matches` で終わることを確かめる（日付の数、各日の行数、ハッシュを照合する）。`just search` で VM 時代のログを引く。
5. **VM の廃止（要確認）**: ユーザーの確認を取り、VM とディスクを消す。さくらのクラウドの管理画面で、残るリソースと課金が無いことを見る。
6. **コードと文書の片付け**: 上の「削除」「変更」を行う。5 より前に `terraform/` を消さない。Azure を読むコード・レシピ・`.env` のキーは残す。
7. **Azure アーカイブの廃止**: 4 の照合が全日付で合い、S3 側で過去ログを引けたら、待たずに消す（了承済み）。照合が 1 日でも合わなければ消さずに報告する。消す対象は ai-logs 専用のリソースグループだけで、agent-log-archive のものには触れない。その後で Azure 関連のコード・レシピ・キーを消す。先に消すと、S3 側に欠けが見つかったときに取り込み直せない。

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                                                                                                                        | 理由                                                                                                                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| VM の削除は `terraform.tfstate` のある端末で行う。VM 用・Azure 用とも `lenovo-windows` にある（`agent-mailbox` の `407e7ee7-b0af-4999-a2f0-fc127f56105d` の返信）。使えなければ、管理画面から VM とディスクを消す | 状態が無いまま `just tf-destroy` を実行しても、何も消えずに成功したように見える                                        |
| Azure のアーカイブは、state が使えなければ `mac` の `az` で専用のリソースグループごと消せる                                                                                                                       | 2026-12-20 に `mac` の `az` から見えるのを確認。既定とは別のサブスクリプションにある                                   |
| Azure の `prevent_destroy` は、消すと決めた時に手で外す                                                                                                                                                           | 過去ログの唯一の写しを、誤って消さないための保護                                                                       |
| 開きっぱなしのセッションは、古い設定のまま VM に送り続ける                                                                                                                                                        | 設定はセッション開始時に読まれる。実行順 2 で丸 1 日の無通信を確かめるのはこのため                                     |
| Codex の app-server デーモンは、再起動するまで古い設定で VM に送り続ける。doctor は設定ファイルだけを見るので検出しない                                                                                           | 2026-12-20 に `mac` で、設定変更前に起動したデーモンを経由した対話が S3 に届いていないのを確認                         |
| 照合が 1 日でも合わなければ、5 に進まない                                                                                                                                                                         | Loki は 14 日、アーカイブは Azure だけにある。消すと戻せない                                                           |
| 旧トークンは VM の停止で使えなくなる。各端末の `settings.json.ai-logs.bak`・`config.toml.ai-logs.bak` は消す                                                                                                      | 使えないトークンでも、バックアップに残し続ける理由が無い                                                               |
| VM の IP アドレスは手放した後に他人へ割り当てられうる                                                                                                                                                             | 切り替え漏れの端末があると、その相手に送信を試みる。証明書の検証で本文は届かないが、5 の前に全端末の doctor を確かめる |

## ルール更新ポイント

- `registry/local-configs.yaml`・`registry/device-setup.yaml`: 旧 `terraform.tfvars` 2 件の削除（Azure 分は実行順 7 の後）
- `skills/.../claude-code-debugging/SKILL.md`: `meta.version`

## 作業単位

番号は「実行順」のもの。

- [x] 1 端末の切り替え（`mac`・`lenovo-windows`・`lenovo-wsl`）
- [x] 2〜4 VM に届かないことの確認、最終日の書き出し、過去ログの移設
- [x] 5 VM の廃止（要確認）
- [x] 6 VM のコードと文書の片付け
- [x] 7 Azure アーカイブの廃止と、Azure を読むコードの片付け

## 中断メモ

- **済んだこと**: 実行順 1〜7（上の「現在の状況」）
- **残り**: `lenovo-windows`・`lenovo-wsl` に残る使わないファイルの削除（上の「残っている作業」）。`lenovo-windows` には依頼済み
- **次にやること**: 依頼 `ce1093fc-06a8-4f30-a44e-7597e34c397f` の返信を見て、消し終えていれば `infra/ai-logs/.gitignore` と README の該当箇所を確かめ、最後のステップへ進む
- **再開条件**: 両端末でファイルの削除が済むこと

## 進め方

- **実行主体**: メインエージェント。ほかの端末の作業は、その端末でユーザーまたはその端末のエージェントが行う。トークンは設定済みの端末の `.env` からユーザーが写し、AI の会話に貼らない。
- **待ち**: 日をまたぐ待ちが 1 回（実行順 2）ある。
