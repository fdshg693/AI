---
type: Plan Step
status: ready
---

# Step 1: 送られてくる JSON と料金の事前調査

## やること

Claude Code と Codex CLI が実際に送る OTLP/JSON を採り、Lambda の受け付け条件と、読むときの変換規則を確定する。

## 調査観点

**クライアントの実物（手元の平文の受け口に送らせて採る）**

- Claude Code を `OTEL_EXPORTER_OTLP_PROTOCOL=http/json` で動かしたときの、パス・`Content-Type`・`Content-Encoding`・本文の大きさ。`claude --settings <一時ファイル>` で渡す（環境変数は `settings.json` の `env` に負ける）
- Codex を `protocol = "json"` で動かしたときの同じ項目。一時の `CODEX_HOME` を使い、普段の設定を触らない。一時の `CODEX_HOME` には認証情報が無いので、ログイン状態の渡し方も確かめる
- 失敗時の再送: 受け口が 429・503 を返したとき、接続できないときに再送するか、同じ本文のまま送り直すか
- 終了時: `claude -p` と `codex exec` で、受け口の応答を 1〜3 秒遅らせたとき、最後のイベントが届くか

**Loki の行との対応**

- 採った JSON を今の VM にも送り（Collector は JSON も受ける）、翌日の日次アーカイブの行（`ts_ns`・`labels`・`line`）と見比べる。`mac` には SSH 鍵が無く、Loki を直接は引けない。見る点は、属性名の `.` から `_` への変換、リソース属性と scope の扱い、数値・真偽値の文字列化、`detected_level` の有無、時刻が `timeUnixNano` と `observedTimeUnixNano` のどちらか
- VM への試験送信は数件にとどめ、ダミーの `service.name` を付けて実ログと区別する

**料金と制約（公式の料金表で確かめる）**

- 東京リージョンの S3（PUT・GET・保存）と Lambda（arm64）の単価、無料枠、月 1.3 万リクエストでの月額
- アカウントの Lambda 同時実行の上限。予約同時実行 2 と停止用の関数を足しても、予約なしの枠が 100 以上残るか

**VM を消すのに要る状態の所在**

- VM 用と Azure アーカイブ用の `terraform.tfvars`・`terraform.tfstate` と、VM の SSH 鍵がどの端末にあるか。どれも `mac` には無い。VM を作ったのは Windows の端末なので、`agent-mailbox` で問い合わせる

## 調査結果

（実行時に、要約と参照 URL をここへ書く。確定した内容は Step 2〜5 の本文へ直接反映する）

## 進め方

- **実行主体**: メインエージェント。実際の `claude`・`codex` を数回動かすので、少額の利用料が出る。
- **TODO化**: 「クライアントの実物」「Loki との対応」「料金と状態の所在」の 3 項目。
- **成果物**: 採った JSON からメールアドレス・アカウント ID・セッション ID・ホスト名を架空の値に置き換え、Step 2・3 のテストデータにする。置き換える前の JSON はスクラッチ領域にだけ置き、コミットしない。
- **見直しの条件**: どちらかのクライアントが JSON で送れない場合は、Step 2 に進まず、protobuf のまま保存して手元で復号する形に概要とプランを直す。
