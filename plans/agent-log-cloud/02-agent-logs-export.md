---
type: Plan Step
status: implementing-done
---

# Step 2: `agent-logs export`

正規化済みの Session と Event を、標準出力へ 1 行 1 JSON で流す。アップロードも DB もこのステップでは作らない。

## やること

`agent-logs export` を足す。`--since` / `--until` / `--tool` / `--project` はセッションの選別だけに使い、選んだセッションのイベントは時刻で切らずに全部出す。フィールド `raw` は出さない。`kind: raw` のイベントは残す。ログのある場所には何も書かない。

## 読むべきファイル

優先して読む:

- `agent-compat/logs/agent-logs/agent_logs/cli.py` — サブコマンドの追加位置、NDJSON の出し方、警告は stderr
- `agent-compat/logs/agent-logs/agent_logs/model.py` — `Session.to_dict` / `Event.to_dict`（`ref` と `raw` は既定で出ない）
- `agent-compat/logs/agent-logs/agent_logs/query.py` — `session_in_range` はセッションの開始・終了で絞る。`iter_events` は `Filters.since` を渡すと、それより前の `ts` を持つイベントを捨てる。export はイベント側に `since` を渡さない
- `agent-compat/logs/agent-logs/AGENTS.md` — 外部送信なし、実行時依存を足さない、認証情報を開かない

必要になったら読む:

- `agent-compat/logs/agent-logs/tests/test_core.py` — CLI テストの形
- `agent-compat/logs/agent-logs/README.md` — コマンド一覧と正規化スキーマの追記位置
- `agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md` — 使い方スキル。フラグ表は転記しない、と書いてある
- `agent-compat/logs/agent-logs/agent_logs/adapters/antigravity.py` 冒頭 — SQLite は一時コピー。大量エクスポート時のディスクに関係する

実行推奨の確認:

- `rg "def cmd_|_ndjson|add_subparsers" agent-compat/logs/agent-logs/agent_logs/cli.py` — コマンド追加の型
- `rg "dependencies" agent-compat/logs/agent-logs/pyproject.toml` — 空のままにする

## 触るファイル

### 新規

- `agent-compat/logs/agent-logs/tests/` 配下の export 用テスト（既存の `test_*.py` の隣）。フィクスチャは既存の架空データを使う

### 変更

- `agent-compat/logs/agent-logs/agent_logs/cli.py` — `export` サブコマンド。出力の組み立てが長くなるなら隣にモジュールを切る
- `agent-compat/logs/agent-logs/README.md` — コマンド一覧に `export` を 1 行。`--since` はセッション選別であること、外部へは送らないことを書く
- `agent-compat/logs/agent-logs/AGENTS.md` — `export` もネットワークとログディレクトリへの書き込みをしない
- `agent-compat/AGENTS.md` — このフォルダの責務の一文に、読み取り専用の `export` を含める
- `agent-compat/_plugin/agent-compat-tools/skills/agent-logs-cli/SKILL.md` — `export` は手元の NDJSON であり外部送信ではない、という一文。本文を変えたので `meta.version` を上げる（`maintenance/scripts/skill/set/bump_skill_versions.py`）

## 決定事項

- 1 行は 1 レコード。行に `record` を置き、値は `session` か `event`。フィールドは既存の `to_dict()` に合わせ、フィールド `raw` とアダプタ内部の `ref` は出さない。`kind: raw` のイベントは出す。`path` / `cwd` / `project` も出す（プロジェクトでの検索に使う。ユーザー名入りのローカルパスが Blob に残る。バケットはローカルログと同じ秘密として扱う）。
- `--since` / `--until` は `session_in_range` まで。イベントのループには時刻フィルタを渡さない。`--since` より前に始まったセッションでも、選ばれていれば先頭のイベントから出す。
- セッション行のあとに、そのセッションのイベント行を続ける。全セッションをメモリに溜めてからイベントを読み直さない。
- アダプタの警告が 1 件でも出たら終了コード 2。警告が無ければ 0。Step 3 は 0 のときだけ、そのツールのカーソルを進める。既存の `search` が警告でも 0 である契約は変えない。`export` だけ変える。出力先が閉じたときの `BrokenPipeError` は 0（バイト数を数えるために捨てる使い方）。
- `--limit` は付けない。件数制限は `sessions` / `search` の表示用で、バックアップの取りこぼしになる。
- 実行時の依存は空のまま。Azure SDK も HTTP クライアントも import しない。
- 実ログをフィクスチャにしない。テストは既存フィクスチャと `AGENT_LOGS_HOME` で行う。`--since` の境界をまたぐセッションで、境界より前のイベントが出力に含まれることをテストする。
- 使い方スキルにフラグ一覧は転記しない。正本は `agent-logs export --help` と README。起動用の `description` は、人がログを探す場面のままにする。`export` はアップロード基盤が呼ぶサブコマンドなので、スキルの起動条件には足さない。本文に「`export` は外部へ送らない」の一文だけ足す。

注意:

- 初回はフィルタ無しだと、Kilo の約 2 GB の DB と Antigravity の一時コピーで時間とディスクを使う。実装時に、フィクスチャでストリームしていること（巨大な中間リストを持たないこと）をテストで見る。実データの所要時間は Step 3 の初回バックフィルで測り、本文は保存しない。
- `sessions --json` の既定件数は 50。アップロード側がこれをループすると欠ける。アップロードは `export` だけを使う。
- アダプタは `--since` をファイル更新時刻の事前絞り込みにも使う（README）。選ばれたセッションの中身は、ファイルが古いイベントを含んでいても切らない。

## ルール更新ポイント

- `agent-compat/AGENTS.md` と `agent-compat/logs/agent-logs/AGENTS.md` の「守ること」に、`export` を含めて外部送信しないことを 1 行足す。このステップで行う。
- 使い方スキルの `meta.version` を、本文変更と同じコミットで上げる。サブモジュールの pre-commit が `skills/CATALOG.md` を再生成する。アンブレラの `skill-catalog.json` はポインタ更新のコミットに含める（[skill-md-commits](../../maintenance/docs/skill-md-commits.md)）。`registry/repo-tools.yaml` は `description` が pyproject 参照のままなので、説明文を変えない限り触らない。

## 計画との差分

差分なし。出力の組み立ては `cli.py` に収まったので、隣のモジュールは切っていない。

## 進め方

- **実行主体**: メイン。`just --justfile agent-compat/logs/agent-logs/justfile test` までこのステップで通す。
- **TODO化**: このステップを 1 項目、1 レビュー単位。コミットは `agent-compat` で行い、続けてアンブレラのポインタを更新する。Step 3 の infra とはコミットを混ぜない。
