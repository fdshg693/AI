# Step 7 の実施記録（2026-12-22、Windows）

すべて完了。[AI-skills #18](https://github.com/fdshg693/AI-skills/pull/18)・[AI-mcps #8](https://github.com/fdshg693/AI-mcps/pull/8)・[AI #30](https://github.com/fdshg693/AI/pull/30) で `main` に入れた。

- マージ後の 4 つのワークフローが通り、3 つのサイトがデプロイされた。
- 公開中の 3 サイトをブラウザで開き、表示とコンソールにエラーが無いことを見た。`skills-site` は検索（API 経由）とスキルの表示も見た。AI の提案は、料金がかかるので実際には動かしていない。
- `skills`・`mcps` の PR では CI が動かないので、`web-lookup` と `admin-web` は手元の検証だけ。

## 更新したもの

| 対象                      | 結果                                                                       |
| ------------------------- | -------------------------------------------------------------------------- |
| `pnpm-lock.yaml`          | 直接の依存 20 件と間接の依存。外したものは無く、コードの修正も要らなかった |
| `web-lookup` の `uv.lock` | `certifi` 2026.11.20、`lxml-html-clean` 0.4.7 だけ                         |
| `admin-web`               | `@types/node` 26.6.12、`js-yaml` 4.3.3                                     |

## 脆弱性のある依存（`just deps-refresh-report` の件数）

| ロック           | 前  | 後  | 残り                                                                                                                         |
| ---------------- | --- | --- | ---------------------------------------------------------------------------------------------------------------------------- |
| `pnpm-lock.yaml` | 27  | 7   | 5 件は `advisories` に登録（`vite` 5、`esbuild` 2 つ、`css-what`、`cross-spawn`）。`@ai-sdk/provider-utils`・`zod` は Step 8 |
| `admin-web`      | 2   | 1   | `dompurify`（登録）                                                                                                          |
| `web-lookup`     | 10  | 8   | `fastmcp`・`mcp`・`pyjwt`・`authlib` など。今回の対象外                                                                      |
| `uv.lock`        | 7   | 7   | Python の初回のまとめ更新で扱う                                                                                              |

## 検証

- 更新の前後で、npm の全パッケージの `typecheck`・`test`・`build` が通った。CI で動かない `aim2`・bridge も含む。
- CI と同じ Node でもテストが通った（`skills-site` は 22、OpenRouter の 3 つは 24）。
- `skills-site`: HTML 138 件のうち 137 件は、ビルド時刻とハッシュのほかに差が無い。残るトップページは、Astro が埋め込むスクリプトの書き方が変わったが、CSP のハッシュはビルドで追従している。配布 ZIP 137 個の中身は同じ。トップ・検索・スキルの画面は、更新前と画像が完全に一致した。
- `tools-site`・`openrouter-site`: 開いた画面の画像が、更新前と完全に一致した。
- `web-lookup`: テスト 25 件が通り、3 ページの取得結果が更新前と同じ。
- `admin-web`: 型検査・テスト 57 件・ビルドが通った。デプロイはしていない。
- `prettier` 3.10.3: `format:check` で指摘されるファイルは更新前と同じ。

## 分かったこと

- `pnpm outdated` は、上げる版が無くても、非推奨のパッケージを一覧に出す。`@secretlint/secretlint-rule-preset-recommend` が `13.1.0 -> 13.1.0` と残り、毎月 issue が立つところだった。`update_locks.py` で除いた。このパッケージは secretlint 14 で本体に入ったので、14 へ上げるときに消す。
- uv は、自分の `[tool.uv]` が無いプロジェクトでは、親フォルダの `pyproject.toml` の設定を読む。
