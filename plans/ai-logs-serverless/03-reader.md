---
type: Plan Step
status: implementing-done
---

# Step 3: 手元で検索・閲覧するスクリプト

## やること

S3 の `otlp/`（新しい形式）と `archive/`（VM 時代の日次 JSONL）を 1 つの行形式にそろえ、手元で検索・閲覧できるようにする。

## 読むべきファイル・実行推奨Grep

**使い勝手と出力を引き継ぐため（優先度: 高）**

- 読む: `infra/ai-logs/docker/archive-exporter/archive_logs.py` の `pull`・`search`・`list` — 引数、時刻の扱い（UTC と `--jst`）、キャッシュ、行の形
- 読む: `infra/ai-logs/scripts/fetch_logs.py` — `just logs` の引数と表示

**変換規則を確認するため（優先度: 高）**

- 読む: [01-research-otlp-json.md](01-research-otlp-json.md) の調査結果
- 読む: `infra/ai-logs/docs/telemetry-data.md` — 属性の一覧と、Loki での名前

## 触るファイル

### 新規（`infra/ai-logs/`）

- `scripts/logs.py` — `logs`・`search`・`pull`・`list`
- `tests/test_logs.py` — 変換・重複の除去・日付の境界・絞り込み。AWS には接続しない

### 変更

- `infra/ai-logs/.env.example` — `LOGS_BUCKET`
- `infra/ai-logs/justfile` — `search`・`pull`・`list` を足す。`logs` は Step 5 まで Loki を見る今のレシピを残すので、S3 用は `logs-s3` とし、Step 5 で `logs` に改名する

## 変換規則

Step 1 で、VM と同じ版・同じ設定の Collector と Loki に通して確かめた。入力と期待する出力の組が `infra/ai-logs/tests/fixtures/` にある（`claude-code`・`codex` は匿名化した実物、`edge-cases` は合成した境界例）。

- **時刻**: `timeUnixNano`。`0` か無ければ `observedTimeUnixNano`（Codex は常にこちら）
- **`line`**: `body` が文字列ならそのまま、`null` か無ければ空文字、構造があれば JSON 文字列。Codex はほとんどが空文字なので、`logs` の表示では `event_name` を補う
- **`labels`**: リソース・イベント・scope の属性を 1 つにまとめる。同じ名前が重なったときは scope の値が残る
- **属性名**: 英数字以外を `_` に変え、数字で始まる名前には `key_` を付ける。入れ子（`kvlistValue`）は `親_子` に展開する
- **値**: すべて文字列。真偽値は `true`・`false`、小数は `2.0` → `2`、`0.0000123` → `0.0000123`（指数にしない）、`1.5e21` → `1.5e+21`。配列は JSON 文字列で、`<` は `\u003c` になる。値の無い属性は空文字
- **足すラベル**: `scope_name`・`scope_version`（空なら付けない）、`observed_timestamp`・`severity_number`・`severity_text`（値があるときだけ）。`observed_timestamp` は、時刻に `observedTimeUnixNano` を使った行には付けない
- **`detected_level`**: `severityText` があればその値（Codex は `INFO` など）、無ければ `severityNumber` から決め（17 → `error`）、どちらも無ければ、本文に `error` を含むとき `error`（`claude_code.api_error` など）、それ以外は `unknown`

## 決定事項・注意点／落とし穴

| 決定・注意                                                                                                  | 理由                                                                                           |
| ----------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 出力の行は今の `ts_ns`・`ts`・`labels`・`line` のまま。属性名は `.` を `_` に変える                         | 過去ログと新しいログを同じ条件で引ける。`--json` と `jq` の使い方も変わらない                  |
| 64 ビット整数は数値・文字列の両方を受ける                                                                   | Claude Code は数値、Codex は文字列で送る（Step 1 で確認）                                      |
| `otlp/` の日付は受信日、検索の日付はイベントの時刻。探す期間の前日分から翌日分まで読み、時刻で絞る          | 日付をまたいで届いたイベントも、時計が進んだ端末のイベントも落とさない                         |
| 重複は、時刻・属性・本文がすべて同じ行だけを除く                                                            | 時刻と本文だけで比べると、同時刻の別イベントが消える（本文はイベント名なので同じになりやすい） |
| `otlp/` のオブジェクトは変わらないので、キャッシュはキーの有無だけで判定する。`archive/` は ETag で判定する | 2 回目以降は一覧の取得だけで済む                                                               |
| ダウンロードは並列（16 程度）。始める前に件数と合計サイズを出す                                             | 小さなオブジェクトが多く、1 つずつでは遅い                                                     |
| バケット名は Terraform の output から取る。取れない端末では `.env` の `LOGS_BUCKET` を使う                  | 読むのに Terraform の初期化を必須にしない                                                      |
| 読むには AWS の認証情報が要る。送るだけの端末には要らない                                                   | トークンは書き込み専用。送信側の設定を増やさない                                               |
| 集計用のコマンドは作らない。DuckDB でキャッシュを読む例を README に 1 つ載せる                              | Grafana の代わりを作り込まない。要るとわかってから足す                                         |
| 壊れた行・知らない形は警告して飛ばし、件数を最後に出す                                                      | 1 件の異常で検索全体が止まるのを避け、黙って減らさない                                         |

**確認すること**

- `tests/fixtures/*.otlp.json` を変換した行が、対になる `*.loki.jsonl` と一致する（ラベルの順序は問わない）
- `--jst --date` で、日本時間の 1 日分だけが出る

## 実行中に判明した変更

- Step 1（2026-12-20）: 「変換規則」を追加。VM のアーカイブとの照合を、テストデータとの照合に変更。
- Step 2（2026-12-20）: バケット名の output は `logs_bucket`。S3 には `just verify-ingest` の合成ログ（`service.name=ai-logs-verify`）も入っている。
- Step 3（2026-12-20）: 「変換規則」の `observed_timestamp` と `detected_level` を直した。後者はテストデータに例が無く、VM 時代のアーカイブ（severity の無い 106,646 行）で確かめた。
- Step 3（2026-12-20）: `--grep` は、本文が空の行ではイベント名を見る（Codex を正規表現で引けるように）。受信日と 2 日以上ずれたイベントは表示されないので、警告を出す。
- Step 3（2026-12-20）: 確認済み: テストデータ 3 組との一致、`--jst --date`、実バケットの 2 件、VM 時代の 117,107 行の読み取り（2.6 秒、304 MB）。S3 の `archive/` はまだ空なので、実バケットでの読み取りは Step 5 で確かめる。

## ルール更新ポイント

なし。使い方は `infra/ai-logs/README.md` に書く（Step 5 でまとめて改める）。

## 進め方

- **実行主体**: メインエージェント。Step 2 と同時に進めるなら、`justfile` と `.env.example` の編集は片方に寄せる。
- **TODO化**: 「変換とテスト」「S3 の読み取りとレシピ」の 2 項目。
