# Step 3 実装メモ

2026-11-26。`infra/agent-log-archive/` を追加し、東日本の非公開 Blob（Hot / LRS）へ正規化 NDJSON を上げる経路を置いた。

## 検証

- `uv run --with pytest python -m pytest infra/agent-log-archive/tests` は、ハッシュ、gzip のバイト列安定、途中で切れたセッションを上げないこと、古いキーを消す前に新しいオブジェクトが見えること、空でない `.env` を上書きしないこと、`10 to destroy` を 0 と数えないこと、生きているロックを奪わないことを確認した。
- `terraform plan` は add 3、change 0、destroy 0。リソースグループ `rg-agent-log-archive`、ストレージアカウント `staloga8c7d36da46a`（Hot / LRS / japaneast）、コンテナ `sessions`（private）。ai-logs の資源は含まれない。その plan を apply した。
- `.env` の接続文字列は空だったので書いた。コンテナ名は example の `sessions` が既に入っており、Terraform の出力と同じなので上書きしていない。
- 本文ではない 2 バイトを `claude/smoke/` に PUT し、一覧に出て、削除したあとに存在しないことを確認した。実ログの export は流していない。

## 実装メモ

- gzip ヘッダに一時ファイル名が入ると、同じ NDJSON でもバイト列が変わる。`filename=""` と `mtime=0` にした。
- オブジェクトキーの sha256 は圧縮前の NDJSON。同じハッシュが既にあれば PUT しない。削除に失敗しても成功時刻は進めないので、次回の同じセッションが削除をやり直す。
- export の終了コードが 0 でも 2 でも、最後まで読めたセッションは置く。コードが 0 以外、警告、または途中で落ちたセッションがあるときは、そのツールの成功時刻を進めない。
- 共有ロックは `temp/run.lock`。Step 4 の取り込みもこのファイルを使う、と Step 4 の決定事項に書いた。
- タスクスケジューラは作業ディレクトリもユーザーの PATH も渡さない。`upload.ps1` が `.umbrella-root` へ移り、`uv` を PATH か mise から探す。

## 完了記録

- 完了範囲: 非公開 Blob の Terraform、アップロード、スケジュール用ラッパーとジョブ見本、`infra` の README / AGENTS、`repo-layout` の `infra/` の行、`registry/local-configs.yaml`。検索 DB は作っていない。
- 検証: 上記のユニットテスト、plan が追加のみであること、apply、接続文字列を値として出さずに PUT / 削除できること。
- 差分: あり。要約はプランの「計画との差分」。実ログの初回バックフィルは未実施（Antigravity は SQLite を一時コピーし、対象は数 GB になりうるため）。
