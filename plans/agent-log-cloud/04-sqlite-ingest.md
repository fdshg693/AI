---
type: Plan Step
status: planning-research
---

# Step 4: 静的ファイルの SQLite 取り込み

Step 1（2026-11-26）で「クラウド DB は作らない」は維持された。Step 3 でオブジェクトキーが `{tool}/{session_id}/{sha256}.jsonl.gz` になっている前提で着手する。このファイルの検索 DB の書き換えは不要。

## やること

Blob 上の gzip JSONL を、ローカル SQLite（FTS5）へ冪等に取り込む。同じスケジュールのあとで検索できる。常時起動のデータベースサーバは立てない。

## 読むべきファイル

優先して読む:

- `agent-compat/logs/agent-logs/agent_logs/model.py` — Session と Event のフィールド。取り込む列はここに合わせ、`raw` は無い
- `agent-compat/logs/agent-logs/README.md` の「正規化スキーマ」 — `null` と 0 の区別、時刻は UTC
- Step 3 で置いた `infra/agent-log-archive/scripts/upload.py` と README — キー形式、処理済みハッシュ、`temp/` の位置
- `infra/ai-logs/README.md` の「アーカイブの検索・ダウンロード」 — 日付範囲と `--grep` の操作感。クエリ言語と保存先は別物なので、フラグの形だけ参考にする

必要になったら読む:

- `infra/ai-logs/docker/archive-exporter/archive_logs.py` の list と ETag キャッシュ — 新規オブジェクトの見つけ方
- `workflow/schedule/ai-schedule/config/jobs.example.yaml` — 取り込みをアップロードと同じジョブに続けるか、ジョブを分けるかの見本

実行推奨の確認:

- `rg "to_dict|tokens_cache" agent-compat/logs/agent-logs/agent_logs/model.py` — 列の過不足
- FTS5 `trigram` — 2026-11-25 に、このリポジトリの `uv run python`（sqlite3 3.50.4）で作成でき、3 文字の日本語（「日本語」）にヒットし、2 文字（「検索」）にはヒットしないことを確認した。実装時に Python が変わっていたら同じ確認をやり直す

## 触るファイル

### 新規

- `infra/agent-log-archive/scripts/ingest.py` — 未取り込みオブジェクトを読み、セッション単位で置き換える
- `infra/agent-log-archive/scripts/search.py` — ローカル DB への全文検索と、セッション単位の表示。ネットワークは使わない

### 変更

- `infra/agent-log-archive/justfile` — `ingest` と `search` のレシピ
- `infra/agent-log-archive/README.md` — 検索例、DB ファイルの場所、消したときの再取り込み
- `infra/agent-log-archive/schedule/job.example.yaml` — 1 ジョブのまま。`upload.ps1` がアップロードのあと取り込みを続ける。ジョブは増やさない

SQLite ファイルは `infra/agent-log-archive/temp/` に置く。infra の `.gitignore` は `temp/` と `*.sqlite3` を無視する。パスを `temp/` の外に出す場合は、そのディレクトリの `.gitignore` に足す。

## 決定事項

- 入力は Blob のオブジェクト。アップロード直後の手元 gzip が同じハッシュなら、それを読んで再ダウンロードしない。手元が無いときは Blob から取る。
- テーブルはセッション 1 枚、イベント 1 枚、取り込み済みハッシュ 1 枚。列は正規化スキーマのフィールドに合わせる。フィールド `raw` の列は作らない。`kind: raw` のイベントは入れる。`path` / `cwd` / `project` も入れる。
- 検索に載せるのは、セッションごとに 1 つのハッシュ。新しさはセッション行の `ended_at`、無ければ `started_at`。同着は Blob の Last-Modified が新しい方。それより古いハッシュは本文を入れ替えずに取り込み済みとして記録する。削除が遅れて古いオブジェクトが残っていても、あとから検索が巻き戻らない。
- 全文索引は FTS5 の `trigram`（イベントの `text` とセッションの `title`）。3 文字以上は trigram。3 文字未満は LIKE で走査する。既定の `unicode61` は使わない。
- 検索 CLI はローカル DB だけを見る。ヒットが無いときの終了コードは `agent-logs search` に合わせ 1。スニペットを出し、全文はセッション指定の表示で出す。結果をファイルに書き出さない。
- 集計レシピはセッション行のトークン列と `cost` だけを足す。イベント行は足さない（1 応答が複数イベントに分かれると二重になる）。`null` は 0 にしない。`agent-logs stats` との一致は保証しない。手元の生ログが残っているあいだの集計は従来の `agent-logs stats`。
- クラウドの Postgres や、ai-logs の VM 上の DB は作らない。
- 取り込みとアップロードのロックは Step 3 と共有し、同時に 2 本走らない。ファイルは `infra/agent-log-archive/temp/run.lock`。

注意:

- DB は派生データ。壊れたり消したりしたら、Blob から作り直せることを README に書く。作り直しで本文をリポジトリにコピーしない。
- FTS の更新はセッション入れ替えの単位で行う。全件の作り直しを日次ジョブの既定にしない（初回と、明示した再構築のときだけ）。
- 検索結果にも会話本文が出る。画面に出すのは利用者の操作のときだけで、スケジュールジョブのログには検索結果を流さない。
- トークン列は `null` を 0 にしない。集計で 0 と「記録なし」を混ぜると、既存の `agent-logs stats` と数がずれる。

## ルール更新ポイント

- 手順の追記先は `infra/agent-log-archive/README.md` のみ。このステップで行う。
- `agent-logs` の使い方スキルには検索 DB の説明を足さない。DB は infra 側の運用であり、CLI の読み取り専用契約の外。

## 進め方

- **実行主体**: メイン。架空の NDJSON で取り込みと再取り込み（同じハッシュはスキップ、新しいハッシュは入れ替え）をテストする。実 Blob がまだ無い段階では、ローカルの gzip を入力にする経路でテストする。
- **TODO化**: このステップを 1 レビュー単位。コミットは `infra`、続けてアンブレラのポインタ。実ログの初回取り込みはコミットに含めない。
