---
type: Plan Step
status: implementing-in-progress
---

# Step 4: 送信設定の切り替えと、最初の 1 台での確認

## やること

`just env-install` と `just codex-install` が新しい受け口の設定を書くようにし、`mac` で実際のログが S3 に届くまでを確かめる。

## 読むべきファイル・実行推奨Grep

**変更箇所を確認するため（優先度: 高）**

- 読む: `infra/ai-logs/scripts/client_env.py` — `load_env_file`・`derive_vars`・`codex_block`・`_ours`
- 読む: `infra/ai-logs/tests/test_client_env.py` — IP とポートを前提にしたテスト
- 読む: `infra/ai-logs/scripts/verify_client.sh` — 到達の確認が Loki への SSH に依存している箇所

**端末チェックへの影響を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/device_setup/checks.py` の `_matches` — URL は scheme・port・path だけを照合し、ポートの省略は 443 とみなす
- Grep: `4318|SERVER_IP|http/protobuf` を `infra/ai-logs`・`registry`・`docs`・`.vscode` で — 書き換え漏れの確認

## 触るファイル

### 変更

- `infra/ai-logs/scripts/client_env.py`・`tests/test_client_env.py` — `.env` の `INGEST_ENDPOINT`・`INGEST_TOKEN` から設定を作る
- `infra/ai-logs/scripts/verify_client.sh` — S3 に届いたことを `scripts/logs.py` で確かめる。AWS の認証情報が無い端末では、今と同じくクライアント側の成功表示だけで判定する
- `infra/ai-logs/docs/client-setup.md`、`README.md`（端末側の設定・クライアント設定の節）、`docs/telemetry-data.md`（送信設定の表と、Codex が引数・出力の本文を送ること） — 送信先・プロトコル・キー名。VM の運用の節は Step 5 で直す
- `.vscode/settings.example.jsonc` — 廃止済みの gRPC・4317 の送信設定が残っているので消す
- `registry/device-setup.yaml`・`docs/integrations/device-setup.md` — 期待値と手順。文書の表は生成する

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                              | 理由                                                                                                                                                                                                      |
| ----------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `client_env.py` は `INGEST_*` だけを読む。`SERVER_IP` しか無い `.env` では、移行の手順を示して止まる                    | 古い値のまま実行して、届かない設定を書くのを防ぐ                                                                                                                                                          |
| `INGEST_ENDPOINT` は `https://` だけを受け、末尾の `/` を除いてから使う                                                 | Function URL は `/` で終わる。そのままつなぐと `//v1/logs` になり 404 になる                                                                                                                              |
| Claude Code にはベース URL を、Codex には `/v1/logs` まで書く                                                           | Codex はパスを自動で足さない（既知の落とし穴）                                                                                                                                                            |
| `codex-install` は、以前このスクリプトが書いた VM 宛ての `[otel]`（IP・4318・`binary`）を、自分のものと認めて置き換える | 今の実装は別サーバー宛てだと止まる。全端末で消してから入れ直す手間を省く。自分で書いた `[otel]` は今までどおり触らない                                                                                    |
| `registry/device-setup.yaml` の期待値は、ポート 443 と JSON に変える。**`mac` での確認が済んでからコミットする**        | コミットを取り込んだ端末で doctor が未移行を不足として出すので、切り替え漏れの検出にそのまま使える                                                                                                        |
| `mac` は `settings.json` に入れ直す。管理者設定（`managed`）を使っている端末は、同じ方法で入れ直す                      | 管理者設定は最優先で、`settings.json` に入れても効かない                                                                                                                                                  |
| 最後のログが欠ける場合は、`CLAUDE_CODE_OTEL_SHUTDOWN_TIMEOUT_MS` を管理する変数に足す                                   | Step 1 では応答を 3 秒遅らせても欠けなかったが、手元の受け口での結果。実際のコールドスタートで確かめる                                                                                                    |
| **着手時にユーザーに確認**: Codex の `[otel]` に `tool_result.max_bytes = 0` を足すか                                   | Codex は `tool_result` にコマンドの出力を載せる（既定は 1 件 2,048 バイトまで）。`0` にすると出力は消えるが、引数（実行したコマンド）は残ることを Step 1 で確かめた。Claude Code は既定でどちらも送らない |

**`mac` での確認（ほかの端末へ広げる条件）**

- Claude Code（CLI・VS Code 拡張）と Codex のログが S3 に届き、`just search` で引ける
- 10 分以上あけてから `claude -p` と `codex exec` を各 5 回動かし、毎回、最後のイベントまで届く
- 1 日使い、イベントの種類と件数が VM 時代と大きく違わない
- `skill-tools doctor` で `ai-logs-claude`・`ai-logs-codex` が通る

## 実行中に判明した変更

- Step 1（2026-12-20）: Codex の出力の本文の扱いを確認事項に追加。Codex は受け口に届かないと再送しないので、切り替え中の欠けは Codex 側に出る。
- Step 2（2026-12-20）: 11 分あけた最初の 1 回の応答は 1.17 秒、続けて送ると 0.17 秒（合成データ、`mac` から各 1 回）。Step 1 で欠けが無かった 3 秒の範囲内。
- Step 4（2026-12-20）: Codex の出力は送らないと決まり（`max_bytes = 0`）、実装した。`mac` を切り替え、コマンドラインからの到達は欠け無しを確認した（[記録](progress/04-mac-verification.md)）。終了待ちの変数は足さない。

### 残りの作業（2026-12-21 以降、`mac` で 1 日使った後）

1. VS Code 拡張のイベントが届いているかを見る（`just search --jst --date <日付> --label terminal_type=vscode`）。出なければウィンドウを開き直す。
2. Codex を対話で使ったログが届いているかを見る。
3. 1 日分のイベントの種類と件数を、VM 時代の平日（`just archive-pull <日付>`）と比べる。
4. `registry/device-setup.yaml` の期待値を変える: `port: 4318` を `443`（2 か所）、`http/protobuf` を `http/json`、`binary` を `json`。`fix` は「`.env` に `INGEST_ENDPOINT` と `INGEST_TOKEN` を入れ」に直す。`docs/integrations/device-setup.md` は生成する（`just --justfile maintenance/scripts/justfile device-setup-doc`）。
5. `skill-tools doctor` で 2 項目が通ることを見て、コミットし、このステップを完了にする。それまで `mac` の doctor は 2 項目を `missing` と出す。

## ルール更新ポイント

- `registry/device-setup.yaml`: `ai-logs-claude`（ポート・プロトコル）、`ai-logs-codex`（ポート・プロトコル）、両方の `fix`

## 進め方

- **実行主体**: メインエージェント。トークンと URL の `.env` への記入は、`mac` では Step 2 の `ingest-token` と `apply` が済ませる。
- **TODO化**: 「client_env.py とテスト」「verify と手順書」「`mac` での確認」「registry と生成文書」の 4 項目。この順に進める。
- **戻し方**: (1) **新しい版のまま** `env-purge` と `codex-purge` を実行する。(2) `client_env.py` を前の版に戻す。(3) `env-install` と `codex-install` を実行する。先に版を戻すと、前の版は新しい `[otel]` や足したキーを自分のものと認めず止まる。VM 用の値は `.env` に残っており、VM は Step 5 まで動いている。
