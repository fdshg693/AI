# Step 1 調査結果の詳細

実施日: 2026-12-20（日本時間）。Claude Code 2.1.353、codex-cli 0.179.0、macOS（arm64）。

## 採り方

- `127.0.0.1` の平文の受け口を自作し、応答の状態コードと遅れを変えて `claude -p`（haiku）と `codex exec` を動かした。本文・ヘッダ・到着時刻を記録し、`Authorization` は記録しなかった。
- Claude Code には `--settings <一時ファイル>` で、Codex には一時の `CODEX_HOME` で送信設定を渡した。Codex のログイン状態は、一時の `CODEX_HOME` に `auth.json` のシンボリックリンクを置くと使えた。実行後も元のファイルは変わっていない。

## 送信の形

| 項目               | Claude Code                                           | Codex                                                                  |
| ------------------ | ----------------------------------------------------- | ---------------------------------------------------------------------- |
| パス               | ベース URL + `/v1/logs`                               | 設定に書いた URL のまま                                                |
| `Content-Type`     | `application/json`                                    | `application/json`                                                     |
| `Content-Encoding` | なし                                                  | なし（`Accept-Encoding: zstd,gzip` は付く）                            |
| 本文               | 25 件の平均 33 KB、最大 54 KB（gzip 後の平均 2.1 KB） | 57 件の平均 15 KB、最大 36 KB（gzip 後の平均 1.1 KB）                  |
| 1 イベント         | 約 1.7 KB                                             | 約 3〜5.5 KB                                                           |
| 送信の間隔         | 5 秒                                                  | 1 秒                                                                   |
| 時刻               | `timeUnixNano`（ミリ秒精度）                          | `timeUnixNano` は `"0"`。`observedTimeUnixNano` だけ                   |
| 本文（`body`）     | イベント名                                            | ほとんどが `null`                                                      |
| 64 ビット整数      | JSON の数値                                           | 文字列                                                                 |
| `service.name`     | `claude-code`                                         | `codex_exec`（過去ログには `codex_cli_rs`・`codex-app-server` もある） |

## 再送

最初の 2 回だけ 429 または 503 を返す受け口と、開始から 10 秒間は接続できない受け口で試した。

| 受け口   | Claude Code                                                      | Codex                                         |
| -------- | ---------------------------------------------------------------- | --------------------------------------------- |
| 429      | 同じ本文（sha256 が一致）を約 0.8 秒後・1.6 秒後に再送。欠けなし | 再送なし。断られた 2 回分のイベントが失われた |
| 503      | 同じ本文を約 1.0 秒後・1.3 秒後に再送。欠けなし                  | 再送なし。断られた 2 回分のイベントが失われた |
| 接続不可 | 接続できるようになってから届いた。欠けなし                       | 接続できない間のイベントが失われた            |

Claude Code の欠けの有無は `event.sequence` の連番で確かめた。Codex には連番が無いので、`codex.conversation_starts`・`codex.user_prompt` などが届いていないことで判断した。接続できない時間が 10 秒を超える場合は試していない。

## 終了時

応答を 0・1・2・3 秒遅らせ、各 2 回。どちらのクライアントも、全回で最後のイベントまで本文が届いた。Claude Code は連番に欠けが無く、Codex は毎回出るイベント（`conversation_starts`・`user_prompt`・`websocket_request`・`turn_ttft`・`sse_event`）がそろった。本物のコールドスタートではなく、手元の受け口での結果。

## Loki の行との対応

VM には送らず、`docker-compose.yml` と同じ版の Collector（0.153.0）と Loki（3.5.0）を、同じ設定ファイルで手元の Docker に立てて採った。匿名化した JSON を送り、24 イベントすべてを元の JSON と突き合わせた。型の境界例は合成データで確かめた。実アーカイブの Claude Code の行（2026-12-16〜18、4,369 行）も、`scope_name`・`observed_timestamp`・`detected_level` など同じラベルを持つ。

規則は [03-reader.md](../03-reader.md) の「変換規則」、データは `infra/ai-logs/tests/fixtures/`。

## 量

VM の過去ログ（Azure のアーカイブ全日付）を、セッションごとに 5 秒で区切って送信回数を見積もった。

- 直近 30 日（2026-11-19〜12-18）: 60,459 イベント、約 1.4 万リクエスト
- 最も多い日（12-07）: 7,999 イベント、約 2,000 リクエスト。5 秒間に最大 44 セッションが重なった
- 2026-11-19 以降のアーカイブに Codex のイベントは無い。Codex は 1 秒ごとに送るので、使えばこの見積もりより増える

## 料金（東京、2026-12-20 の公式の価格表）

| 項目                     | 単価                      |
| ------------------------ | ------------------------- |
| S3 標準 PUT              | 0.0047 USD / 1,000 件     |
| S3 標準 GET              | 0.0037 USD / 10,000 件    |
| S3 標準 保存             | 0.025 USD / GB・月        |
| Lambda リクエスト        | 0.20 USD / 100 万件       |
| Lambda 実行時間（arm64） | 0.0000133334 USD / GB・秒 |
| Lambda 無料枠            | 月 100 万件・40 万 GB・秒 |

月 1.4 万リクエストで約 0.07 USD（ほぼ PUT）。月 6 万リクエストでも約 0.3 USD。S3 の無料枠は見込んでいない。

- 価格表: `https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/{AWSLambda,AmazonS3}/current/ap-northeast-1/index.json`
- Lambda の無料枠: https://aws.amazon.com/lambda/pricing/
- 予約同時実行の制約（予約なしの枠を 100 残す）: https://docs.aws.amazon.com/lambda/latest/dg/configuration-concurrency.html
- OTLP の再送してよい状態コード（429・502・503・504）: https://opentelemetry.io/docs/specs/otlp/
- Codex の `otel.*` の設定: https://developers.openai.com/codex/config-reference
