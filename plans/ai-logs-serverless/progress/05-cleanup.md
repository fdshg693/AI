# Step 5: コードと文書の片付け（2026-12-23、mac）

## 消したもの

- `infra/ai-logs/`: `docker/`、`terraform/` 直下の VM 用ファイル、`terraform/archive/`、`scripts/` の `fetch_logs.py`・`verify_pipeline.sh`・`archive_azure.sh`・`import_archive.py`
- `justfile` の VM・Loki・Azure のレシピ。`logs-s3` は `logs` に改名した
- `.env.example` の VM・Azure のキー、`registry/` の `terraform.tfvars` 2 件

## 確かめたこと

- 消す前に `just list` で、S3 の `archive/` に 2026-07-20〜12-21（UTC）がそろっていることを確認
- `just test`: 80 件成功、1 件スキップ
- `just logs`・`just search`（VM 時代の 2026-12-21 と、移行後の 2026-12-22）が結果を返す
- 文書のリンクと見出しへの参照に切れは無い
- VM・Azure の state と `terraform.tfvars` のパスは、今も gitignore の対象

## 計画との差分

- `.gitignore` の VM・Azure 用の行を残した（理由は Step 5 の「実行中に判明した変更」）
- `otel-reference.md` は ai-logs との比較表をやめ、`otel-stack/` だけの表にした。スキルの本文からスキルの外のパスを参照しないため。比較はスキルの `README.md` に残した
- `scripts/client_env.py` の、VM 宛ての `[otel]` を置き換える処理は残した
