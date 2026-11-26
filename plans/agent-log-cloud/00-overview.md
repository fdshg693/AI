---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-confirm-storage-cost.md](01-confirm-storage-cost.md) — 保存先と検索 DB の費用を確定する
- [x] [02-agent-logs-export.md](02-agent-logs-export.md) — `agent-logs export`（ローカル NDJSON。ネットワークなし）
- [x] [03-blob-upload.md](03-blob-upload.md) — 非公開 Blob への定期アップロード
- [ ] [04-sqlite-ingest.md](04-sqlite-ingest.md) — 静的ファイルの SQLite（FTS5）取り込みと検索

# ローカル AI ログのクラウド保存と検索

`agent-logs` が正規化したローカルログを、定期的にクラウドの静的ファイルとして残し、そのファイルを検索用 DB に取り込む。実装は Step 1 の費用確認が終わってから着手する。

## 要件

- Claude Code・Cursor・Cline・Kilo Code・Antigravity・Codex のローカルログを、`agent-logs` の正規化結果（Session / Event。元レコードのフィールド `raw` は含めない。`kind: raw` のイベントは残す）として、この PC から非公開のオブジェクトストレージへ定期的に上げる。
- 基盤の定義は `infra/agent-log-archive/` に新設する。`infra/ai-logs` の VM・Compose・ストレージアカウント・OTLP トークンは使わない。
- 上げた静的ファイルを定期的に検索できる DB へ取り込む。v1 の検索 DB は、同じファイルを入力にするローカル SQLite（FTS5）とする。
- 会話本文は秘密情報を含みうる。リポジトリ、公開バケット、コマンドのログ出力には残さない。

## 実装ステップ

1. [01-confirm-storage-cost.md](01-confirm-storage-cost.md) — Japan リージョンの公式料金で、下の費用判断が覆らないことを確認する。覆る場合は Step 3・4 の決定を書き換えてから実装する。
2. [02-agent-logs-export.md](02-agent-logs-export.md) — 読み取り専用の一括出力。アップロード処理はここに入れない。
3. [03-blob-upload.md](03-blob-upload.md) — ストレージと、Windows タスクスケジューラから呼ぶアップロード。
4. [04-sqlite-ingest.md](04-sqlite-ingest.md) — オブジェクトを入力にした取り込みと、手元での全文検索。

Step 2 は Step 1 と独立して着手できる。Step 3 は Step 1 と Step 2 の両方が終わってから。Step 4 は Step 3 のオブジェクト配置に依存する。

## 主要な決定事項

| 決定                                                                                                                               | 理由                                                                                                                                                                                                                                                                                                                                                                                                                          |
| ---------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 新基盤は `infra/agent-log-archive/`。`infra/ai-logs` の資源は共有しない                                                            | 既存基盤は OTLP のホットログ（Loki 14 日 + Cool アーカイブ）。こちらはローカルファイルの全文で、保持とアクセス経路が違う。入口は [repo-layout](../../maintenance/docs/repo-layout.md) の「インフラ定義」                                                                                                                                                                                                                      |
| クラウドへ出すのは `agent-logs` の正規化 NDJSON（gzip）。ツール固有の生ファイルは上げない                                          | スキーマが Session / Event に揃う。認証情報ファイルはアダプタが開かない。フィールド `raw` は元レコードで、検索にも保存にも不要。`kind: raw` は未知レコードなので残す                                                                                                                                                                                                                                                          |
| 増分の `--since` はセッションを選ぶだけ。選んだセッションは全イベントを 1 オブジェクトにする                                       | `iter_events` は `since` より前のイベントを捨てる。増分の末尾だけを保存してセッションを入れ替えると、それより前の本文が検索から消える                                                                                                                                                                                                                                                                                         |
| `agent-logs` は読み取りと標準出力まで。HTTP もクラウド SDK も足さない                                                              | [agent-logs の AGENTS.md](../../agent-compat/logs/agent-logs/AGENTS.md) は外部送信なし・実行時依存なし。送信は infra 側のスクリプト                                                                                                                                                                                                                                                                                           |
| オブジェクトは Azure Blob（Hot、LRS）、新規のリソースグループとストレージアカウント。セッションごとに最新の 1 オブジェクトだけ残す | この PC の読取対象は合計で数 GB（下の表）。Step 1（2026-11-26）の東日本公式料金では、Hot LRS の容量は最初の 50 TB が 0.020 USD/GB・月（約 3.16 円）。20 GB なら月約 0.40 USD（約 63 円）。世代を残すと容量が累積する。Hot に最低保持は無く、削除操作は無料なので、新しいハッシュの PUT が成功したあと古いキーを消せる。さくらオブジェクトストレージはバケット月額 495 円（税込）が下限。既存の ai-logs 用アカウントとは分ける |
| 同一性は圧縮前 NDJSON の SHA-256。同じハッシュは再 PUT しない                                                                      | gzip のヘッダに現在時刻が入ると、同じ本文でもバイト列が毎回変わる。キーは `{tool}/{session_id}/{sha256}.jsonl.gz`                                                                                                                                                                                                                                                                                                             |
| 定期実行は手元の `ai-schedule`。登録されるコマンドは PowerShell ラッパー                                                           | `ai-schedule` は `powershell.exe -File` だけを登録し、作業ディレクトリもユーザーの PATH も渡さない。ラッパーがアンブレラのルートへ移って `uv` を起動する。送信元はこの PC なので、クラウド側に常駐ワーカーは置かない                                                                                                                                                                                                          |
| v1 の検索 DB はローカル SQLite。全文索引は FTS5 の `trigram`。クラウドの常時起動 DB は作らない                                     | Flexible Server の最小枠（B1ms、東日本）はコンピュートが月約 3,003 円（0.026 USD/時）。ストレージ最小 32 GiB は別課金で月約 699 円。停止中もストレージ課金は残る。数 GB の全文検索には過剰。既定の `unicode61` は日本語の文をほぼ 1 トークンにするため、本文中の語にヒットしない。`uv run python` の sqlite3 3.50.4 で FTS5 は作成できることを確認済み                                                                        |
| 検索用 DB を後からクラウドへ移すときの入力は、同じ静的ファイル                                                                     | DB は派生データ。ファイルが残っていれば取り込み先だけ替えられる                                                                                                                                                                                                                                                                                                                                                               |

費用の出典は Step 1。2026-11-26 の東日本公式料金では、Blob の行と検索 DB の行は覆らなかった（20 GB の Hot は月約 63 円。B1ms のコンピュートだけで月約 3,003 円）。覆る条件は Step 1 に残してある。

### この PC の読取対象の大きさ（2026-11-25、ディレクトリサイズ。エクスポートサイズではない）

| 場所                                                        | サイズ    | 備考                                                                                              |
| ----------------------------------------------------------- | --------- | ------------------------------------------------------------------------------------------------- |
| `~/.claude/projects`                                        | 516 MB    | Claude Code のセッション                                                                          |
| `~/.cursor` の `agent-transcripts`                          | 26 MB     |                                                                                                   |
| `~/.cline/data/logs`                                        | 351 MB    |                                                                                                   |
| `~/.local/share/kilo/kilo.db`                               | 2.1 GB    | SQLite。会話以外の行を含む                                                                        |
| `~/.gemini/antigravity` `antigravity-cli` `antigravity-ide` | 約 2.3 GB | アダプタは transcript と SQLite を読む。ディレクトリ全体が本文ではない。SQLite は一時コピーで開く |
| Codex の `sessions`                                         | 無し      | この PC には無い                                                                                  |

`~/.gemini` の browser profile（296 MB）と `bin`（230 MB）はアダプタの読取対象外。認証情報（`.credentials.json`、Cline の `secrets.json`、Kilo の `auth.json` など）はアダプタが開かない。

## 変更/新規ファイル一覧

各ファイルの役割と、実装前に読むものは各ステップに書く。

### 新規

- `infra/agent-log-archive/` 一式（README、justfile、`.env.example`、`.gitignore`、アップロードと取り込みのスクリプト、Terraform、`ai-schedule` 用の PowerShell ラッパーとジョブ見本）
- `agent-compat/logs/agent-logs` の `export` サブコマンドとテスト

### 変更

- `agent-compat/AGENTS.md`（このフォルダの責務は検索・集計に `export` を含める）
- `agent-compat/logs/agent-logs/README.md` と `AGENTS.md`
- `agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md`（`export` の有無と、外部へは送らないことの一文。`meta.version` を上げる）
- `infra/README.md` と `infra/AGENTS.md`
- `maintenance/docs/repo-layout.md` の `infra/` の行
- `registry/local-configs.yaml`（`.env` と `terraform.tfvars`）

`workflow/schedule/ai-schedule/config/jobs.yaml` は gitignore 済みの手元ファイル。サンプルは `infra/agent-log-archive/` に置き、`jobs.example.yaml` は変えない。`registry/repo-tools.yaml` と `ai-tools.yaml` は変えない（`export` は既存 CLI のサブコマンド。infra はツールとして登録しない）。

## ルール更新ポイント

- Step 2: `agent-compat/AGENTS.md` と `agent-compat/logs/agent-logs/AGENTS.md` に、`export` もネットワークを使わずログのある場所へ書き込まない、と追記する。使い方スキルは上の SKILL.md。本文を変えるとサブモジュール側の `skills/CATALOG.md` と、アンブレラのポインタ更新時の `skill-catalog.json` が再生成される（[skill-md-commits](../../maintenance/docs/skill-md-commits.md)）。
- Step 3: `infra/README.md` と `infra/AGENTS.md` に `agent-log-archive` を 1 行足す。`maintenance/docs/repo-layout.md` のサブモジュール表で `infra/` の中身にこのディレクトリを足す。`registry/local-configs.yaml` にローカル設定を宣言する。
- Step 4: 検索の手順は `infra/agent-log-archive/README.md` に書く。`maintenance/docs/` に新しい概念ドキュメントは作らない。

## 進め方

- **実行主体**: メインのエージェントが進める。Step 1 の料金ページの再確認だけは、結果を Step 3・4 に反映する前にメインが採否を判断する。
- **TODO化**: 各ステップを 1 項目にする。サブモジュール内の変更は、そのリポジトリのコミットのあとアンブレラでポインタを更新する（[committing](../../maintenance/plugin/skills/committing/SKILL.md)）。Step 3 は infra のコミットと、アンブレラの `registry/`・`maintenance/docs/`・ポインタ更新を分ける。
- **着手順**: Step 1 を終えるまで Step 3・4 に入らない。Step 2 は先に進めてよい。実装着手前に、レビュー反映後の初版を `uv run plans/snapshot_plan.py plans/agent-log-cloud` で凍結する。
