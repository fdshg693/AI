---
type: Plan Step
status: implementing-done
---

# Step 3: 非公開 Blob への定期アップロード

Step 1（2026-11-26）で Azure Blob Hot・新規アカウントは維持された。Step 2 の `export` がある前提で着手する。保存先の書き換えは不要。

## やること

`infra/agent-log-archive/` を新設し、Terraform で非公開の Blob コンテナを作る。手元のスケジュールが `agent-logs export` の出力を gzip して上げる。上げたオブジェクトが、Step 4 の取り込み入力になる。

## 読むべきファイル

優先して読む:

- `infra/ai-logs/terraform/archive/` — 別 state、`terraform.tfvars.example`、`prevent_destroy`、接続文字列の出し方。資源の名前とコンテナはコピーしない
- `infra/ai-logs/docker/archive-exporter/archive_logs.py` — Blob への put、ETag、日付キー、上書きを避けるマーカー。日次 1 ファイルの形はそのまま使わない
- `infra/ai-logs/.gitignore` — tfvars と tfstate を無視する範囲
- `registry/local-configs.yaml` の `infra/ai-logs` の 2 行 — 宣言の書き方
- `workflow/schedule/ai-schedule/ai_schedule/windows_task.py` の `build_run_command` — 登録されるのは `powershell.exe -File` と引数だけ。作業ディレクトリは付かない
- `workflow/schedule/issue-agent/scripts/check.ps1` — リポジトリへ `Set-Location` してから `uv run` するラッパーの先例。カレントは issue-agent 自身。今回のラッパーはアンブレラのルート（`.umbrella-root` があるディレクトリ）へ移る
- `workflow/schedule/ai-schedule/AGENTS.md` — `jobs.yaml` の項目と、`ai-schedule sync` までが反映であること
- `agent-compat/logs/agent-logs/README.md` の「注意」 — 本文に秘密が入りうること

必要になったら読む:

- `infra/ai-logs/README.md` の「アーカイブの使い方」 — Cool の上書きを避けている理由。今回は Hot だが、再 PUT しない方針の背景
- `infra/README.md` と `infra/AGENTS.md` — ディレクトリ一覧の追記位置
- `maintenance/docs/repo-layout.md` のサブモジュール表 — `infra/` の行
- `maintenance/docs/repo-layout.md` の「ローカル設定ファイル」 — example だけコミットする規則

実行推奨の確認:

- `rg "local_configs:" -A 6 registry/local-configs.yaml` — 既存の infra 宣言
- `rg "azurerm|storage_account" infra/ai-logs/terraform/archive` — provider とアカウントの置き方

## 触るファイル

### 新規

- `infra/agent-log-archive/README.md` — 何を上げるか、ai-logs との境界、初回と日次の手順、秘密の扱い
- `infra/agent-log-archive/justfile` — init / plan / apply、アップロード、一覧。apply は「0 to destroy」のときだけ、という ai-logs の archive レシピと同じガードを置く
- `infra/agent-log-archive/.env.example` — 接続文字列のキー名だけ
- `infra/agent-log-archive/.gitignore` — tfvars、tfstate、`.terraform/`
- `infra/agent-log-archive/terraform/` — provider、変数、ストレージアカウント、プライベートコンテナ、出力。`terraform.tfvars.example`
- `infra/agent-log-archive/scripts/upload.py` — ツールごとに `export` を起動し、セッション単位で gzip して put する
- `infra/agent-log-archive/scripts/tf_apply.py` — plan の destroy が 0 のときだけ apply し、空の `.env` キーに接続文字列を書く
- `infra/agent-log-archive/requirements.txt` — アップロードスクリプトの依存（Blob SDK）。`agent-logs` の依存には入れない
- `infra/agent-log-archive/tests/test_upload.py` — Azure も実ログも使わないユニットテスト
- `infra/agent-log-archive/schedule/upload.ps1` — 自分の位置から親を辿って `.umbrella-root` を見つけ、そこをカレントにしてアップロードを 1 回実行し、終了コードを返す
- `infra/agent-log-archive/schedule/job.example.yaml` — `ai-schedule` の 1 ジョブ。`script` はこの `upload.ps1` の絶対パス。引数は空

### 変更

- `infra/README.md` — 中身の一覧に 1 行
- `infra/AGENTS.md` — 運用詳細の見方に 1 行（ai-logs の README を指している文の隣）
- `maintenance/docs/repo-layout.md` — サブモジュール表の `infra/` の中身
- `registry/local-configs.yaml` — `infra/agent-log-archive/.env` と `infra/agent-log-archive/terraform/terraform.tfvars`

`workflow/schedule/ai-schedule/config/jobs.example.yaml` は変えない。実ジョブは手元の `jobs.yaml`（gitignore 済み）に、見本をコピーして足す。

## 決定事項

- リソースグループ、ストレージアカウント、コンテナは ai-logs 用（`rg-ai-logs-archive` とそこのアカウント）とは別。サブスクリプションは同じでよい。アカウントとコンテナは `prevent_destroy`。
- コンテナのパブリックアクセスは無し。閲覧用の VM も Grafana も置かない。
- ティアは Hot、冗長は LRS。Step 1（2026-11-26）では Hot は覆っていない。
- オブジェクトキーは `{tool}/{session_id}/{sha256}.jsonl.gz`。`sha256` は圧縮前 NDJSON（セッション 1 行と、そのセッションの全イベント）のハッシュ。gzip はヘッダの時刻を 0 に固定し、同じ本文なら Blob のバイト列も同じにする。ハッシュが既存なら PUT しない。
- 新しいハッシュの PUT が成功したら、同じ `{tool}/{session_id}/` の古いキーを消す。検索と容量の正は最新の 1 オブジェクト。削除に失敗した回は、次回の同じセッションで再試行する。消す前に新しいオブジェクトが見えることを確認する。
- ローカル状態（ツールごとの最終成功時刻と、直近ハッシュ）は `infra/agent-log-archive/temp/` に置く。infra の gitignore で `temp/` は無視される。
- 増分はツールごとに `export --tool <name> --since <時刻>` を 1 プロセスで実行する。`--since` は前回成功時刻の 24 時間前。渡す文字列は UTC の ISO 8601 で `Z` を付ける（タイムゾーン無しはローカル時刻として解釈される）。終了コード 0 のときだけ、そのツールの成功時刻を進める。2 のときは進めない。初回はそのツールの `--since` 無し。
- セッションの gzip は、そのセッションのイベントを最後まで読み終えてから PUT する。途中で警告が出たセッションの一時ファイルは上げない。
- 起動は `uv run --project agent-compat/logs/agent-logs agent-logs export`。Blob SDK は ai-logs と同様、`uv run --with-requirements` でその場に用意する。infra を uv workspace のメンバーにしない。`upload.ps1` はタスクスケジューラの PATH に依存せず、`uv` を見つける（PATH、無ければ mise）。見つからなければ非 0 で終わり、カーソルは進まない。
- スケジュールは 1 日 1 回。PC がオフの日は、次の成功までそのツールの `--since` が前回のままなので追いつく。重複起動は `temp/run.lock` で 1 本にする。Step 4 の取り込みも同じファイルを使う。
- セッション id に `/`、`\`、制御文字が含まれる、空、`.`、`..`、末尾の空白か `.` のときは、そのセッションを上げない。そのツールの成功時刻も進めない。
- `just apply` の接続文字列は、既存 `.env` にキーが無いときだけ足す。ai-logs の `archive-env` と同じで、既存の秘密を上書きしない。
- 標準出力に本文を流さない。失敗時のメッセージはパスとハッシュと HTTP 状態までにし、JSON 行は出さない。
- ステージ用の gzip も `temp/` に置き、成功後に消してよい。検索用の恒久コピーは Blob 側。

注意:

- `terraform.tfstate` はアカウントキーを含む。ai-logs と同様 gitignore。コミットしない。
- Antigravity は読取時に SQLite を一時コピーする。初回バックフィルはディスク空きを見てから流す。
- 本文に秘密が入りうる。バケットはローカルログと同じ秘密として扱う。サンプル出力を README に貼らない。
- アップロードスクリプトを `agent-logs` パッケージに入れない。

## ルール更新ポイント

- このステップで `infra/README.md`、`infra/AGENTS.md`、`maintenance/docs/repo-layout.md`、`registry/local-configs.yaml` を更新する。
- 新規の `.env` と `terraform.tfvars` は example だけをコミットする。宣言を `registry/local-configs.yaml` に足す（[repo-layout のローカル設定](../../maintenance/docs/repo-layout.md)）。
- `maintenance/docs/` に独立した概念ドキュメントは作らない。境界は `infra/agent-log-archive/README.md` に書く。

## 進め方

- **実行主体**: メイン。Terraform の apply は、plan が意図した追加だけであることを確認してから行う。破壊を含む plan では apply しない。
- **TODO化**: このステップを 1 レビュー単位。コミットは (1) `infra` サブモジュール、(2) アンブレラの `registry/`・`maintenance/docs/` と infra ポインタ。実ログの初回バックフィルはコミットに含めず、バイト数と所要時間だけ README の運用節に残すかは、本文が混ざらない範囲で実装時に判断する。

## 計画との差分

- apply の「0 to destroy」は `scripts/tf_apply.py` が plan 要約の destroy 数を見てから、保存した plan だけを適用する。ai-logs のレシピは同じ規則をコメントに書いていただけなので、`10 to destroy` を 0 と誤認しない実装にした。
- justfile は [justfile の規約](../../maintenance/docs/justfile-conventions.md) に合わせ、PowerShell と `mise exec` にした。
- `upload.ps1` は PATH のあと、mise の既定のインストール先（`%LOCALAPPDATA%\mise\mise.exe`、`%USERPROFILE%\.local\bin\mise.exe`）も見る。タスクスケジューラの PATH には mise が無いことがある。
- 実ログの初回バックフィルは流していない。Terraform は追加だけを適用した。疎通確認用のオブジェクトは削除済みで、本文のバイト数は README に書いていない。詳細は [progress/03-implementation-notes.md](progress/03-implementation-notes.md)。
