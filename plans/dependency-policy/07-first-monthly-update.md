---
type: Plan Step
status: implementing-done
---

# Step 7: 最初の月次更新（npm）

## やること

Step 6 の手順どおりに npm のまとめ更新を 1 回行う。手順に無理や抜けがあれば直し、方針を確定させる。

## 読むべきファイル

- `maintenance/docs/dependency-policy.md` の月次の手順、Step 6 で立った issue（[#29](https://github.com/fdshg693/AI/issues/29)）
- 上げる対象の変更点。画面や出力に関わる `astro`・`react`・`marked`・`sanitize-html`・`vite` を優先する

## 触るファイル

- `pnpm-lock.yaml`（`just locks-update npm`）
- `skills/plugins/web-lookup/skills/web-lookup/uv.lock` — `lxml-html-clean`・`certifi` を上げる
- `maintenance/docs/dependency-policy.md`、`registry/versions.yaml` — 試して分かったこと
- `mcps/dynamic_prompt/admin-web/package.json`・`pnpm-lock.yaml` — `@types/node` と `js-yaml`
- `skills/` の `web-lookup`・`doc-transcription` の `pyproject.toml` — 空の `[tool.uv]`
- `maintenance/scripts/check/update_locks.py` とテスト — 非推奨のパッケージの誤検出

## 決定事項・注意点／落とし穴

- `admin-web` の `@types/node` は 24 のまま残っている。Node 26 で動くようになった（Step 4）ので、26 へ上げる。
- 2026-12-22 の時点で、`locks-update npm` が上げる直接の依存は 20 件。テストの無いものだけが使う依存は自動で外れる。`jscpd`・`knip`・`zod` は版を完全に固定しているので、範囲の更新では上がらない。
- まとめて上げて失敗したら、原因の 1 つを外して先に進む。外したものは issue に残し、必要なら例外に登録する。
- `web-lookup` は月次の対象外（CI でテストが動かない）だが、外部の HTML を扱う部品に脆弱性があるので、「影響しうるもの」として上げる。手元のテストと、実際のページの取得で確かめる。
- `skills-site` は、CI のビルド・検証・テストに加えて、画面を開いて検索とスキルの表示を見る。検証の対象外の見た目の崩れは、CI では分からない。
- `prettier` を上げて整形の結果が変わったら、整形だけのコミットに分ける。
- 脆弱性の件数を更新の前後で比べる。`tools-site` の `vite` 5 系（`vitepress` 経由）のように、範囲の中では消えないものが残る。残ったものは、`registry/versions.yaml` の `advisories` に登録するか決める。

## 実行中に判明した変更

詳細は [progress/07-first-monthly-update.md](progress/07-first-monthly-update.md)。

- 完了した。[PR #30](https://github.com/fdshg693/AI/pull/30) で `main` に入れ、CI と公開サイトを確かめ、issue #29 に結果を書いた。issue は Python の更新が済むまで開いておく。
- `admin-web` の `js-yaml` は版を完全に固定していて脆弱性が残っていたので、同じ 4 系の 4.3.3 へ上げた。デプロイは Step 8 の 1 と一緒に行う。
- Step 6 の待機期間の設定が、下位の `web-lookup`・`doc-transcription` にも効き、実行するだけでロックが書き換わっていた。空の `[tool.uv]` で止めた。
- 残った脆弱性のうち、上流の版指定で上げられない 19 件の ID を `advisories` に登録した。`@cline/agents` と `zod` は [Step 8](08-found-issues.md) の 8 に移した。

## ルール更新ポイント

- `dependency-policy.md`: 実際にかかった手間、確かめ方、外した依存。続けられないと分かったら、頻度や範囲を減らす案をユーザーに出す。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「更新と検証」「方針の見直し」「記録」の 3 つ。
- **完了条件**: 全ワークフローが通り、公開サイトが動く。月次の issue に、済んだものと残り（Python の初回のまとめ更新）を書いてある。issue は Python の更新が済むまで開いたままでよい。
