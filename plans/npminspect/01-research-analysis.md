---
type: Plan Step
---

# Step 1: 解析方法の残りの不明点の調査

> [00-overview.md](00-overview.md) の続き。計測値と試し方 → [progress/01-research-results.md](progress/01-research-results.md)

## やること

試作で分からなかった点を、実際の tarball で確かめる。製品コードは書かない。結果はこのファイルに要約し、Step 2〜5・7 の本文を直接直す。

## 調査観点

- **TypeScript 7 の API**: `typescript/sync` で、公開名の列挙と別名の解決ができるか。Windows・Linux で動くか、入れる容量はどれくらいか。6.0 系に決めた判断を覆すほどの利点（7 系でしか読めない構文など）があるか
- **入口の決め方**: `exports` の条件（`types`・`import`・`require`・`node`・`default`、`types@…`、独自の条件）、`typesVersions`、`*` を含むサブパスから、読む型定義を 1 つに決める規則。`zod` は入口の条件しだいで `.d.cts` と `.d.ts` に分かれる
- **入口がモジュールでない型定義**: `declare module "…"`（`@types/node`）、グローバルの宣言、`export =`（`@types/lodash` など）の公開名の出し方
- **型定義の無いパッケージ**: `allowJs` で ESM の `.js` からどこまで取れるか。CommonJS（`lodash`）で諦める条件と、`@types/<name>` の有無を調べる方法（スコープ付きは `@types/scope__name`）
- **実装の場所**: `.d.ts.map` と同梱の `src/`、隣の `.js` にある同名の宣言から、実装の行をどこまで正しく出せるか
- **解析の負荷**: 型定義の多いパッケージや圧縮された `.js` での時間とメモリ。解析を別プロセスか Worker に分け、制限時間とメモリの上限を付ける方法
- **`--import` の導入方法**: 一時ディレクトリへの `pnpm add` で、スクリプトの無効化、公開から 7 日の待機、利用者の設定（`.npmrc`・親の workspace・グローバルの store）からの分離ができるか

対象は `zod`・`ai`・`hono`・`commander`・`lodash`・`@types/node`・`@types/lodash`・`react`・`@types/react`・`express`・`typescript`。足りない型があれば足す。

## 調査結果

2026-12-24 に、約 35 パッケージの tarball で確かめた。後続のステップには反映済み。

- **TypeScript 7 の API**: `typescript/sync` で公開名の列挙も別名の解決もでき、Windows と Linux（WSL）で 6.0.3 と同じ件数になった。速さは数倍だが、OS ごとの実行ファイル（約 30 MB）を別プロセスで動かす。6.0.3 で構文エラーになる型定義は無かったので、6.0 系のままにする。
- **入口の決め方**: 自作の規則は要らない。tarball を `node_modules/<name>` に見せかけ、`.mts` からの import として TypeScript に解決させれば、`types@…`・`typesVersions`・隣の `.d.ts` まで処理される。解決できない入口は無かった。`import` と `require` で公開名が変わったのは `axios` と `jquery` だけ。
- **特殊な型定義**: `export =` は `getExportsOfModule` では足りず、`getExportsAndPropertiesOfModule` で取れる（`@types/lodash` は 142 件が 449 件になる）。`@types/node` は `getAmbientModules` で 117 モジュールを列挙できる。
- **型定義の無いパッケージ**: ESM も CommonJS も同じ API で取れ、実行時の名前とほぼ一致した。`lodash` は 0 件になるので、「JS で 0 件、かつ `export =` も無い」を諦める条件にする。
- **実装の場所**: `.d.ts.map` は 345 件中 344 件で正しい行を指した。無いときは、`.` の JS を型チェッカーで読んで定義まで辿る方法が使える。隣の `.js` を同名で探す方法は、`commander`・`axios` で 1 件も取れないので採らない。
- **解析の負荷**: 多くは 1 秒前後・約 200 MB。最大は `mermaid` の 4.6 秒・759 MB。Worker の `resourceLimits` でメモリ不足になっても本体は生き残り、無限ループも `terminate()` で止まる。
- **`--import` の導入方法**: 一時ディレクトリに専用の `pnpm-workspace.yaml` を置けば、スクリプトの無効化・7 日の待機・親の workspace と利用者の設定からの分離ができる。ただし環境変数 `pnpm_config_*` はこのファイルより優先される。公開直後の依存を固定しているパッケージ（`ai` の latest）は導入に失敗する。

## 作業単位

- [x] TypeScript 7 の API と入口の決め方を確かめ、Step 2・3 に反映する
- [x] 特殊な型定義・型定義の無いパッケージ・実装の場所・解析の負荷を確かめ、Step 3・4・5 に反映する
- [x] `--import` の導入方法を確かめ、Step 7 に反映する

## 進め方

- **実行主体**: メインエージェント。後続の前提になる判断なので委任しない。パッケージごとの計測は並列で流す。
- tarball と試作のスクリプトはスクラッチパッドに置き、コミットしない。
