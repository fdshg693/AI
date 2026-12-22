# Step 8 の実施記録（2026-12-22、Windows）

1・2・6 だけを行った。3・4・7・8 は着手できる日の前、5 は PR が要る。

## 1. `admin-web` のイメージのタグ

- `gcloud` を偽物に差し替えたコピーで `task cloud:admin:build` を実行した。渡したタグと、`admin_image.auto.tfvars` に書かれたタグが一致した。
- ユーザーの了承を得て、`task cloud:admin:deploy` を実行した。`plan` の差分は `admin-web` のイメージ 1 件だけで、適用後は差分なし。
  - リビジョンは `dynamic-prompt-admin-00004-nlf` から `dynamic-prompt-admin-00005-c6m` へ切り替わり、通信の 100% を受けている。
  - タグは `20261222-211202-4658f43`。ダイジェストは Cloud Build の出力と一致（`sha256:54675426…`）。
  - 新しいリビジョンのログに警告・エラーは無い。`cloud:admin:check` と `cloud:mcp:health` も成功した。
  - サインイン後の画面は見ていない。
- `terraform plan` の実行中は state がロックされ、Windows では `terraform output` を使うタスク（`cloud:mcp:health` など）が失敗する。同時に実行しない。

## 2. `task cloud:admin:check`

- 原因は 3 つ重なっていた。
  - 変数名 `path` が `PATH` を上書きし、`curl` が見つからない。
  - それを直しても、Task から呼んだ `curl` は `-o /dev/null` に書けず、終了コード 23 で失敗する。Windows では `NUL` にした。
  - PowerShell から実行すると `grep` が無い。`curl` の `-w` で状態コードと IAP のヘッダーを取り、`grep` を使わない形にした。
- 公開中のサービスに対し、Git Bash と PowerShell の両方で成功した（3 つのパスとも 302 で、IAP の応答）。macOS・Linux では動かしていない。

## 6. `claude-docker` の Python 3.13

- イメージをビルドし直し、Python 3.13.18 で `claude-agent-sdk` 0.2.201 を読み込めた。
- `CLAUDE_DOCKER_TEST=1` で結合テストを含む 10 件が通り、1 件は Windows では対象外（POSIX の終了処理）。実際の API は呼んでいない。
- `just versions-check` の警告が 0 件になった。
- ほかの端末では、`docker build -t claude-docker:local workflow/claude-docker` をやり直す。
