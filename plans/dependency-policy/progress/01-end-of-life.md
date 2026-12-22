# Step 1 の実施記録（2026-12-22、Windows）

## 変えた版

| 対象                                                                  | 前                | 後        |
| --------------------------------------------------------------------- | ----------------- | --------- |
| `skills-site` の `apiRuntime`                                         | `node:20`         | `node:22` |
| `engines`（`skills-site` の API・`openrouter`・`linear-cli`・`aim2`） | `>=20`            | `>=22`    |
| `tsup` の `target`（`openrouter`・`aim2`）                            | `node20`          | `node22`  |
| `tsup` の `target`（`refresher`）                                     | `node22`          | `node24`  |
| `@types/node`（`openrouter-site`・`openrouter`・`aim2`）              | 20.19.43          | 22.20.8   |
| `@types/node`（`refresher`）                                          | 20.19.43          | 24.19.5   |
| `skills` の単体スクリプト 7 つの `requires-python`                    | `>=3.9`・`>=3.10` | `>=3.11`  |
| `review` の 3 スクリプトの `pathspec`                                 | 範囲なし          | `>=1,<2`  |
| `terraform`（`mise.toml`）                                            | 1.15.8            | 1.17.3    |

- `pnpm-lock.yaml` の差分は `@types/node` とその依存（`undici-types`）だけ。
- `pathspec` 1.1.1 では、`diff_common.py` が使う `gitwildmatch` は動くが非推奨の警告が出る。2 系で消えるおそれがあるので上限を付けた。

## 検証

| 対象                                         | 結果                                                                                                                    |
| -------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| プランの検索                                 | 対象は残っていない                                                                                                      |
| `skills-site`（Node 22.24.0）                | テスト 42 件が成功。API の 2 つの関数は読み込めた。Functions ランタイム上では動かしていない                             |
| `openrouter`・`openrouter-site`・`refresher` | 型検査とテストが成功。`openrouter` と `refresher` はビルドも成功                                                        |
| `aim2`                                       | 型検査・テスト 122 件・ビルドが成功                                                                                     |
| CLI 3 つ（Node 22.24.0）                     | `--version` で起動した                                                                                                  |
| 単体スクリプト 7 つ（Python 3.11）           | `--help` で起動した。`uncommitted_report.py` と `search_playwright_docs.py` は実際に使った                              |
| Terraform 1.17.3 の `validate`               | 8 ルートとも成功。`.terraform.lock.hcl` の差分なし                                                                      |
| Terraform 1.17.3 の `plan`                   | `agent-log-archive`・`ai-logs/terraform/archive`・`dynamic_prompt` は差分なし。state も変わっていない。`apply` は未実施 |

`plan` をしなかったのは、`agent-mailbox`・`ai-logs/terraform/ingest`・`skill-tools-telemetry`・`openrouter-site`（この端末に AWS CLI と `terraform.tfvars` が無い）と、`azure-speech`（state と `terraform.tfvars` が無い）。

## デプロイ後の確認（2026-12-22）

- [AI#26](https://github.com/fdshg693/AI/pull/26) を `main` に入れた（`ced3551`）。PR と `main` の CI はすべて成功。
- 公開中の `skills-site` は `ced3551` のビルドになり、API は Node 22.24.0 でビルドされた。
- `/api/suggest` と `/api/search` は 200 を返した。提案は 4 種類の質問のうち 3 つで妥当な候補が出た。残り 1 つ（コミットメッセージの書き方）は候補なしで、該当するスキルを公開していないためとみられる。応答は 4〜23 秒とばらつく（デプロイ前は 1 回だけ測って 12 秒）。
- `openrouter-models` 0.1.3 の Release は、アンブレラではなく `tools` の `main` に入った時点で出た。
