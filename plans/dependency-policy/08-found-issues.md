---
type: Plan Step
status: implementing-in-progress
---

# Step 8: 途中で見つかった問題をまとめて直す

## やること

Step 1〜7 の途中で見つかり、その場で直さなかったものを直す。新しく見つかったら、下の表に足す。

| #   | 直すもの                                                                                                                                                                      | 見つけた所                           | 着手できる時期     | 状態                             |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------ | ------------------ | -------------------------------- |
| 1   | `task cloud:admin:deploy` を実行しても、`admin-web` が新しいイメージに切り替わらない                                                                                          | [Step 4](04-align-toolchain.md)      | いつでも           | 修正済み。デプロイでの確認が残る |
| 2   | `task cloud:admin:check` が、Windows の端末で `curl` を見つけられず失敗した                                                                                                   | Step 4                               | いつでも           | 済み                             |
| 3   | uv を 0.13.15 から 0.14 系へ上げる                                                                                                                                            | Step 4                               | 2026-12-25 以降    | 未着手                           |
| 4   | `model-refresh.yml` が、新しい Node・pnpm で動くことを確かめる                                                                                                                | Step 4                               | 2027-01-01 以降    | 未着手                           |
| 5   | `pr-agent.yml` が、固定したイメージで動くことを確かめる                                                                                                                       | Step 4                               | 次に PR を出した時 | 未着手                           |
| 6   | `workflow/claude-docker` のイメージの Python を 3.12 から 3.13 へ上げる（`just versions-check` の警告）                                                                       | [Step 5](05-policy-and-check.md)     | いつでも           | 済み                             |
| 7   | `pyproject.toml` の `exclude-newer-package` から `fastmcp`・`fastmcp-slim` を消し、`uv lock` する                                                                             | [Step 6](06-monthly-report.md)       | 2026-12-29 以降    | 未着手                           |
| 8   | `cline` の bridge の `@cline/agents` を 0.2.3 へ、`zod` を 4.6.6 以降へ上げ、`aim2` 側の `zod` 4.4.3 も上げる（脆弱性の修正。どちらもマニフェストか月次の除外で止まっている） | [Step 7](07-first-monthly-update.md) | 2026-12-24 以降    | 未着手                           |

## 読むべきファイル

- 1・2: `mcps/dynamic_prompt/taskfiles/cloud/admin.yml` と、手本の `taskfiles/cloud/mcp.yml`。`Taskfile.yml` の `ADMIN_IMAGE_TAG`、`docs/INFRA.md` の「Image versions」「Admin web」
- 3: uv 0.14.0 以降のリリースノート
- 6: `workflow/claude-docker/` の `Dockerfile` と、テスト・README
- 4・5: [gh-actions-lifecycle](../../maintenance/docs/gh-actions-lifecycle.md)

## 触るファイル

- 1・2: `taskfiles/cloud/admin.yml`、`Taskfile.yml`、`infra/terraform/terraform.tfvars.example`、`docs/INFRA.md`（どれも `mcps/dynamic_prompt/` の中）
- 3: `pyproject.toml` の `required-version`、`mise.toml`、`.devcontainer/Dockerfile`、`tools/.github/workflows/tool-release.yml` の 2 か所、`mcps/dynamic_prompt/infra/Dockerfile`
- 6: `workflow/claude-docker/Dockerfile`
- 4・5: 失敗したときだけ、そのワークフロー
- 7: `pyproject.toml`、`uv.lock`
- 8: `workflow/agentflow/src/agentflow/cores/cline/bridge/package.json`、`pnpm-lock.yaml`

## 決定事項・注意点／落とし穴

- **1 の原因は、イメージのタグが `latest` で固定なこと。** terraform に差分が出なかった。`task cloud:admin:build` が、ビルドごとのタグを `infra/terraform/admin_image.auto.tfvars`（gitignore）に書くようにした。
- 1 は、実際に `task cloud:admin:deploy` を実行し、新しいリビジョンに切り替わることを確かめて終わりにする。ユーザーの了承を得てから行う。
- 2 の原因は、ループの変数名 `path`。Windows の Task では `PATH` と同じ変数になり、`curl` を見つけられなくなっていた。
- 3 の `required-version` は `>=0.14,<0.15` にする。`main` に入れたら、全端末で `mise install` が要る。
- 3 で変わる uv 0.14 の既定: キャッシュの形式、Windows・macOS でのシステム証明書の利用、`UV_LOCKED`・`UV_FROZEN` を付けたときのスクリプトのロックの扱い。
- 3 で MCP のイメージが変わる。デプロイは、1 の確認と一緒にすると 1 回で済む。ユーザーの了承を得てから行う。
- 6 は、イメージをビルドし直し、`claude-agent-sdk` が 3.13 で動くことを確かめる。
- 8 の 0.2.3 は、`dify-ai-provider`（古い `zod`）と `@langfuse/*`（古い `@ai-sdk/provider-utils`）への依存をやめている。`cross-spawn` は残る（`registry/versions.yaml` の `advisories` に登録済み）。bridge と `aim2` のテストは CI で動かないので、手元で動かす。
- 5 は、PR に `/review` などをコメントすると動く。OpenAI の API の料金がかかる。

## 実行中に判明した変更

- 1・2・6 を 2026-12-22 に行った。残りは、着手できる時期を待っている。検証の詳細は [progress/08-found-issues.md](progress/08-found-issues.md)。
- 初回デプロイの手順（`INFRA.md`）に `cloud:admin:build` が抜けていたので足した。

## ルール更新ポイント

- `mcps/dynamic_prompt/docs/INFRA.md`: `admin-web` のイメージの切り替え方と、戻し方。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 表の 1 行を 1 つの TODO にする。着手できるものから進める。
- **完了条件**: 表の全部が済み、`task cloud:admin:deploy` だけで新しいリビジョンに切り替わる。最後に完了記録を書き、`plans/dependency-policy/`・`plans/dependency-refresh/` を削除する。
