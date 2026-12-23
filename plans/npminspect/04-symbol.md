---
type: Plan Step
---

# Step 4: `--symbol`

> [03-public-surface.md](03-public-surface.md) の続き。Step 1 の調査結果は反映済み。

## やること

`npminspect <name>@<版> --symbol <名前>` で、一致した定義を `パス:開始行-終了行: シグネチャ` の形で stdout に出す。実装の場所が分かれば、それも出す。

## 読むべきファイル・実行推奨Grep

**検索の規則と出力を合わせるため（優先度: 高）**

- `tools/pyinspect/README.md` の「`--symbol`」
- `tools/pyinspect/pyinspect_core/surface.py` の `search_symbol`・`find_inherited`・`_match_order`
- `tools/pyinspect/tests/test_symbol.py`

## 触るファイル

### 新規

- `tools/npminspect/src/symbol.ts`・`tests/symbol.test.ts`

### 変更

- `tools/npminspect/src/cli.ts`・`src/inspect.ts`・`src/surface.ts`・`README.md`

## 決定事項・注意点／落とし穴

- 引ける形は、`ZodString`、`ZodString.min`、`zod/v4#ZodString`（サブパスの指定）。サブパスと名前の区切りは `#` にする。`.` や `/` ではパッケージ名やサブパスと見分けられない。
- 公開名を先に探し、無ければ `tree/` の中の宣言（公開されていないものも）を探す。大文字と小文字は区別し、あいまい検索はしない。
- クラス・インターフェースのメンバーは継承したものも引ける。継承元は stderr に書く。辿れない基底（依存のクラス）があれば、その旨も stderr に書く。
- オーバーロードと、宣言の結合（同名の `interface` と `const` など）はすべて出す。
- 実装の場所は、型定義の行の次に `パス:開始行-終了行: implementation of <名前>` として出す。行の形は定義と同じで、行が増えることだけが pyinspect との意図した差（README に書く）。上限の件数には数えない。探し方は次の順で、どちらでも決まらなければ出さずに stderr で「実装は `<入口の .js>` を Grep する」と案内する。
  1. 型定義の `.d.ts.map` が指すファイルが `tree/` にあり、その位置の文字列が名前と一致するとき（`ai`・`rxjs`）。
  2. `.` か指定したサブパスの JS の入口を、`.d.ts` を見せないホストで Step 3 と同じ Worker で読み、同じ公開名を定義まで辿る。`exports.X = X`・`{ X }`・`X: Y` は右辺の名前も辿る。着いた先が関数・クラス・変数・関数の代入のときだけ使う。`Object.defineProperty(exports, …)` や再 export の行で止まったとき、圧縮されたファイルのとき（`dayjs`）は使わない。
- 隣の `.js` を同名で探す方法は使わない。`commander` と `axios` では 1 件も取れず、`.cjs` では `exports.X = void 0` などが重複して当たる。
- 実装側の名前は公開名と違うことがある（`moment` の `utc` は `createUTC`）。`implementation of` には引いた名前を書く。
- メンバーの実装は、2 で着いたクラスの中の同名のメンバーを出す。無ければ継承元を辿る。JS の読み込みに 1〜2 秒かかるので、`--symbol` のときだけ行う。
- 上限は 50 件・シグネチャ 1,000 文字。一致なしは終了コード 6、実体なしは 4 で、どちらも stdout は空。`--diff` とは同時に使えない（終了コード 2。Step 5 で足す）。

## 計画との差分

- 変更したファイルに `program.ts`（再 export の追跡とメンバーの検索を公開）・`surface-worker.ts`（`query` があれば検索する）・`config.ts` が加わった。索引の解析とは別の Worker で、並行して動かす。
- `(in <クラス名>)` をシグネチャの後ろに付ける。`readonly` や `get` が前に付くので、名前の前には足せない。
- 公開名は全入口の分を出す。`#` を付けたときと、依存からの再 export に当たったときは、`tree/` の中の宣言は探さない。
- 実装の案内は、メンバーならクラスの場所を書く（`zod` の `ZodString.min`）。値の無いフィールドに着いたら、そのファイルを書く（`hono` の `Hono.get`）。型だけのパッケージでは何も書かない。
- 圧縮されたファイルの中の宣言は探さない。行の範囲では読めないため。

検証: `ai` の `generateText`（`src/` に着く）、`commander` の `Command.option`、`moment` の `utc`、`hono` の `Context.json`、`zod` の 3 系の `ZodString.min` で、実装の行を読んで確かめた。`zod` の 4 系の `ZodString.min` と `hono` の `Hono.get` は、実行時にメンバーを足すので実装の行は出ず、案内になる。1 回 3 秒前後。

## ルール更新ポイント

- `README.md` に「`--symbol`」の節を足す。

## 作業単位

- [x] 公開名・非公開の宣言・メンバー（継承を含む）の検索と出力
- [x] 実装の場所と README

## 進め方

- **実行主体**: メインエージェント。
- 検証: `zod` の `ZodString.min`、`ai` の `generateText`、`hono` の `Hono.get`（継承・プロパティ）、`commander` の `Command.option` で、出た行を実際に読んで確かめる。
