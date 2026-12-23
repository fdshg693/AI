---
type: Plan Step
---

# Step 3: 公開名・定義の場所・シグネチャ

> [02-fetch-and-index.md](02-fetch-and-index.md) の続き。Step 1 の調査結果は反映済み。

## やること

サブパス（`.`・`./v4` など）ごとに、公開名・定義の場所・シグネチャを索引の Public surface に書く。

## 読むべきファイル・実行推奨Grep

**書式と「不確か」の示し方を合わせるため（優先度: 高）**

- `tools/pyinspect/README.md` の「Public surface」
- `tools/pyinspect/pyinspect_core/surface.py` の `format_surface`・`format_name`・`_fit_signature` — 上限と省略の書式
- `tools/pyinspect/tests/test_surface.py`

**入口の情報を受け取るため（優先度: 高）**

- `tools/npminspect/src/layout.ts`

## 触るファイル

### 新規

- `tools/npminspect/src/program.ts` — Worker の中で動かす TypeScript のプログラムの作成（入口は `layout.ts` が解決したもの）
- `tools/npminspect/src/surface.ts` — 公開名の列挙と書式
- `tools/npminspect/tests/surface.test.ts`

### 変更

- `tools/npminspect/src/inspect.ts`・`src/index-file.ts` — 節の差し込み
- `tools/npminspect/README.md`

## 決定事項・注意点／落とし穴

- 公開名は `getExportsAndPropertiesOfModule` で列挙する。`getExportsOfModule` では、`export =` の値が持つ関数（`@types/lodash` の 307 件）も CommonJS の名前（`react`・`semver`）も出ない。同じ名前が 2 回返ることがあるので、名前で重複を除く。
- `export type { X }` で出るクラスは、別名を解決すると値に見える（`hono` の `HonoRequest`）。`ts.isTypeOnlyExportDeclaration` で見分け、型として表示する。別名が何段も続くときは途中の段も見る。
- 解決先に宣言が無い別名は `external` にする。`export *` の依存は型チェッカーの結果に現れないので、`export *` の文を辿って見つける（`vue` の `.` は、実行時の 172 件のうち 2 件しか取れない）。
- `export =` があるときは、値そのものを `export =` の 1 行として先頭に書く。`minimist` のように、名前が無く関数だけを出すパッケージがあるため。
- 入口がモジュールでないとき（`@types/node`）は、`getAmbientModules` のうち `tree/` で宣言されたものを、サブパスの代わりにモジュール名で並べる。`node:fs` と `fs` のように中身が同じものは `same as` でまとめる。グローバルの宣言は件数と名前だけを 1 節に書く。
- 公開名が 0 件のモジュールには 2 種類ある。型定義なら「宣言の結合だけ」（`@types/react` の `./canary`）と書き、`Partial` にしない。`.js` で `export =` も無ければ `Partial` にする（`lodash`）。
- `typescript` の依存は `~6.0` で書く。`^` やメジャー指定なしだと 7 系に上がったときに API ごと無くなる。
- ファイルの読み込みは `tree/` の中と TypeScript 自身の標準ライブラリだけに限る。既定のホストは親ディレクトリの `node_modules` を探すので、このリポジトリに入っている別の版の依存を拾い、結果が実行場所で変わってしまう。`types` の自動読み込みも切る。
- 依存は取得しない。依存からの再 export は `external: <パッケージ名>` と書き、存在しない扱いにしない。`export * from "<依存>"` は展開できないので、その入口を `Partial` にする。
- シグネチャは型チェッカーが推論した文字列ではなく、宣言の本文から作る。依存が無いので、推論では型が `any` に化ける。
- 型定義を優先し、無ければ `.js` を ESM も CommonJS も同じ方法で読む（`allowJs`）。どちらでも取れない入口は `Partial` と理由を書き、`@types/<name>` があればそのコマンド例を添える（スコープ付きは `@types/scope__name`。404 なら無し。`deprecated` のものは中身の無いスタブなので案内しない）。`@types` の有無を調べる通信は、型定義が無く、調査結果がまだ保存されていないときだけ行う。版がキャッシュ済みなら通信しない約束を守るため、キャッシュ命中時には行わず「未確認（`--refresh` で確認）」と書く。通信に失敗しても索引は作る。
- 型だけの公開名（`interface`・`type`）と値の公開名を区別して表示する。
- 別のサブパスと公開名・定義がすべて同じ入口（`zod` の `.` と `./v4`）は、`same as .` の 1 行にまとめる。
- 表示の上限は、サブパス 8 件、サブパスごとに 200 件、1 行 160 文字。解析は全部の入口に対して行い、表示だけを絞る（`hono` は 70 サブパス）。`.` を先頭に置く。`*` を含むサブパスは展開せず、パターンのまま書く。
- 解析は `worker_threads` の Worker で動かし、制限時間 60 秒（`terminate()`）と `resourceLimits.maxOldGenerationSizeMb: 2048` を付ける。メモリ不足（`ERR_WORKER_OUT_OF_MEMORY`）でも本体は落ちず、索引を残せる。実測の最大は `mermaid` の 4.6 秒・759 MB。
- 解析に失敗しても索引は作り、理由を Public surface に書く。

## 計画との差分

- ファイルを分けた。`program.ts`（列挙と定義の追跡）・`signature.ts`（1 行のシグネチャ）・`surface-worker.ts`（Worker のエントリ。`tsup.config.ts` にも足した）・`surface.ts`（起動と書式）。
- Step 4・5 で使う構造化した結果は `readSurface` が返す `Surface`。シグネチャは 10,000 文字まで持ち、表示のときに切る。
- `same as` は、先に出た入口の節に `Same as` の 1 行で書く。`@types/node` では `node:` 付きの名前が 50 件を超え、別の行にすると長いため。
- 値を先、型だけの名前を後に並べる。200 件で切れても、呼び出す側が探す名前が残る。
- `declare module` で別の入口が足した名前は、その入口を import しない限り出さない。全入口を 1 つのプログラムで読むので、混ざるため。
- `@types` の案内は、`Partial` のときだけでなく、型定義の無いパッケージ全部に出す。

検証: 公開名（値）を実行時と比べ、`zod`・`hono`・`commander`・`date-fns`・`three`・`chalk`・`ai` で一致した。`semver`・`express` は `default` を除いて一致、`react` は開発用のビルドだけにある 2 件、`dayjs` は型定義と実体の差だけ。

## ルール更新ポイント

- `README.md` に、公開名の決め方・`Partial` の意味・`external` の意味・`typescript` を 6.0 系に留める理由を書く。

## 作業単位

- [x] 入口の解決と、型定義からの公開名・場所・シグネチャ
- [x] `declare module`・`export =`・`.js` だけのパッケージ、`Partial` と `external`
- [x] 表示の上限・重複のまとめ・README

## 進め方

- **実行主体**: メインエージェント。
- 検証: Step 1 の対象パッケージで索引を作り、`.` の公開名を、別に入れた同じ版を実際に import した結果（値の名前）と比べて、差を説明できることを確かめる。Step 1 の試作では、`zod`・`ai`・`commander`・`date-fns`・`three`・`semver` で差が無かった。
