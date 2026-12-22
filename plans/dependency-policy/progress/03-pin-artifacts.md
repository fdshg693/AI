# Step 3 の実施記録（2026-12-22、Windows）

デプロイと、デプロイ後の確認は未実施。

## イメージ

手元でビルドして確かめた。Cloud Build でのビルドはまだ行っていない。

| 確認                                   | 結果                                                                                          |
| -------------------------------------- | --------------------------------------------------------------------------------------------- |
| 版が `uv.lock` と一致するか            | 本体以外の 79 個が、書き出した一覧と全部一致（`fastmcp` 4.2.11、`mcp` 2.3.0）                 |
| `/health`                              | 成功                                                                                          |
| 言語の受け渡し（新旧両方のプロトコル） | `determine_language` のあと、`language` を渡した `get_past_topics` が成功                     |
| Cloud Build に送るファイル             | 一覧が入り、`.env`・`*.db`・tfvars・state は入らない（`gcloud meta list-files-for-upload`）   |
| `cloud:mcp:build`                      | `task --dry` で、一覧の書き出し、ビルドごとのタグ、`mcp_image.auto.tfvars` への記録を確かめた |
| `terraform validate`                   | 合格                                                                                          |

`uv pip check` をビルドに入れた。本体は依存を解決させずに入れるので、一覧の不足に気づけるのがここだけになるため。

## CLI の上限

- `tools` の 15 個と `workflow` の 3 個に書いた。`uv.lock` の差分は範囲の記述だけで、入る版は 1 つも変わっていない。

## テスト

全メンバーと `maintenance/scripts`、ワークスペース外の `claude-docker` で実行した。失敗は 28 件で、内訳は [Step 2 の記録](02-fastmcp-4.md#検証)にある既知の失敗と同じ（`agentflow` 19、`automation` 4、`skill-tools` 2、`agent-tooling` 2、`issue-to-pr` 1）。

並列に実行するため `UV_NO_SYNC=1` を付けたところ、`maintenance/scripts` の 4 件も失敗した。uv がこの変数と `--frozen` を同時に受け付けないためで、変数を外すと通った。
