# Step 6 の実施記録（2026-12-22、Windows）

すべて完了。[PR #28](https://github.com/fdshg693/AI/pull/28) で `main` に入れ、`dependency-refresh.yml` を 2 回動かした。1 回目で [issue #29](https://github.com/fdshg693/AI/issues/29) が立ち、2 回目は同じ issue が更新された。CI でも全部の情報源を読めた。

## 待機期間

- uv は、設定した直後の `uv lock` が失敗した。4 つの CLI が `fastmcp>=4.2.11`（当日公開）を下限にしているため。`fastmcp`・`fastmcp-slim` を 2026-12-23 までの日付で外した。
- ロックの版で変わったのは `opentelemetry-api` の 1.46.2 → 1.46.1 だけ。`uv lock --check` は、その後も通る。
- pnpm は、今のロックが 7 日の設定で通った。写しの上で期間を 60 日に延ばすと、`pnpm install --frozen-lockfile` が `ERR_PNPM_MINIMUM_RELEASE_AGE_VIOLATION` で失敗した。

## `uv audit` と `pip-audit`

同じ `uv.lock` で比べた。`uv audit` は 27 件、`pip-audit` は 29 件。

- `pip-audit` は `orjson` の 3 件を 2 回ずつ数えていて、重複を除くと 26 件。
- 残りの 1 件は `langgraph` で、`uv audit` だけが出す（同じ ID が `langgraph-sdk` には両方で出る）。
- 以前の 77 件と 46 件の差は、当時の版とロックでは確かめ直していない。

## 確かめたこと

| 対象                              | 結果                                                                                      |
| --------------------------------- | ----------------------------------------------------------------------------------------- |
| `just deps-refresh-report`        | 全部の情報源を読めた。約 6 秒                                                             |
| `locks-update python`（写しの上） | 68 件を更新し、`uv lock --check` が通った。更新後の依存でのテストはしていない             |
| `locks-update npm`（写しの上）    | 直接の依存 20 件と間接の依存を更新。`package.json` は不変で、`--frozen-lockfile` が通った |
| Dependabot alerts                 | 4 リポジトリで有効。`uv.lock` の分も出た。更新 PR は無効のまま                            |

有効にした直後の alerts は、アンブレラが npm 121 件・pip 27 件、`mcps` が 10 件、`skills` が 40 件、`infra` が 0 件。

## 実装メモ

- pnpm 12 のロックは YAML の文書が 2 つある。1 つ目は pnpm 自身の版で、依存は 2 つ目にある。
- `[tool.uv.exclude-newer-package]` に書いた依存は待機期間が効かないので、まとめ更新では上げない。
- リポジトリの外では `mise.toml` の版が効かず、古い uv が `exclude-newer` の書式を読めずに失敗する。
