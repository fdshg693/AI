---
type: Plan Step
---

# Step 2: 取得・キャッシュ・索引

> [01-research-analysis.md](01-research-analysis.md) の続き。Step 1 の調査結果は反映済み。

## やること

`npminspect <name>[@<版または dist-tag>]` で tarball を取得・展開し、`index.md` のパスを stdout に出せるようにする。Public surface の節は、この時点では「未対応」と 1 行書く。

## 読むべきファイル・実行推奨Grep

**そろえる仕様を確認するため（優先度: 高）**

- `tools/pyinspect/README.md` — 出力契約、通信を省く条件、終了コード
- `tools/pyinspect/pyinspect_core/inspect.py` の `_inspect_offline`・`_inspect_locked`、`cache.py`、`index.py` — キャッシュ判定、完了の印、ツリーの畳み方と上限
- `tools/pyinspect/tests/test_inspect.py`・`test_cache.py`・`test_index.py` — 移すべき境界条件

**Node の CLI の作りと規約を確認するため（優先度: 高）**

- `tools/openrouter/`（`package.json`・`tsup.config.ts`・`tests/`） — ビルドとテストの構成
- `maintenance/docs/tool-conventions.md` — レイヤー設定、`--version`、テストの OS 依存
- `tools/web-research/tav-cli/tav_core/environment.py`・`config.example.toml` — レイヤー設定の参照実装

**版の決まりを確認するため（優先度: 中）**

- `maintenance/docs/dependency-policy.md`、`pnpm-workspace.yaml`
- `.github/workflows/model-refresh.yml` — CI で pnpm を入れ、1 パッケージだけ導入する見本

## 触るファイル

### 新規（`tools/npminspect/`）

- `package.json`・`tsconfig.json`・`tsup.config.ts`・`.gitignore`・`config.example.toml`
- `README.md`・`AGENTS.md`・`CLAUDE.md`
- `src/bin.ts` — bin のエントリ（process との接続だけ）
- `src/cli.ts` — 引数の解釈と終了コード
- `src/config.ts` — 定数・エラーの型・レイヤー設定
- `src/registry.ts` — 指定の解釈、メタデータと tarball の取得、検証
- `src/archive.ts` — tarball の安全な展開
- `src/cache.ts` — 状態ファイル、完了の印、置換
- `src/layout.ts` — 入口（サブパス）の解決・型定義の有無・テストのディレクトリの検出
- `src/index-file.ts` — `index.md` の組み立て
- `src/inspect.ts` — 全体の流れ
- `tests/` — 上に対応するテストと、メモリ上で tarball を作る補助

### 変更（アンブレラ）

- `pnpm-workspace.yaml`・`pnpm-lock.yaml` — ワークスペースに追加
- `.github/workflows/umbrella-check.yml` — `npminspect` の型検査とテスト。pnpm の導入と `pnpm install --frozen-lockfile --filter npminspect` も要る（今は無い）

## 決定事項・注意点／落とし穴

**指定と取得**

- 受け付けるのは `name`、`name@<完全な版>`、`name@<dist-tag>`（スコープ付きも同じ）。範囲・URL・`npm:`・`git+` は終了コード 2。先頭の `@` はスコープなので、版の区切りは 2 文字目以降の `@` で探す。
- 版なしは `latest` と同じ扱い。dist-tag は毎回レジストリで解決し、確定した版でキャッシュする。通信に失敗したらキャッシュで代用せず、手元にある版を stderr に出して終了コード 1（pyinspect と同じ）。
- パッケージか版がレジストリに無ければ終了コード 3 で、stdout は空。どちらが無いかを stderr に書く。
- メタデータは 1 版分のエンドポイントだけを使う。全版分は大きすぎる。スコープ付きの名前は `/` を `%2f` にする。項目の型は信用せずに読む（`lodash@1.0.0` の `engines` は配列）。
- キャッシュは `temp/npm-inspect/<name>/<version>/`。スコープは `@scope/name` の 2 段のまま使う。`+build` を除いた版で引く。
- `deprecated` は索引の Metadata と stderr に出すだけで、取得も終了コードも変えない。PyPI の yanked-latest のような拒否はしない。
- 完全な版の実体がキャッシュにあれば通信しない。`--refresh` でメタデータを取り直し、`deprecated` の変化を反映する。tarball は `integrity` が同じなら取り直さない。

**サイズと検証**

- 上限は 2 つ。ダウンロードするバイト数（既定 50,000,000）と、展開後の合計（その 10 倍）。`unpackedSize` があれば取得前に展開後の上限と比べる。圧縮サイズは事前に分からないので、`Content-Length` と受信量で判定し、超えた時点で止める。超えたら metadata-only（終了コード 4）。
- 受信後に `integrity` を検証する。無い古い版は `shasum` を使う。どちらかが合わなければ終了コード 1 で、何も残さない。

**展開**

- `tar`（node-tar）を使い、先頭の 1 階層は名前を見ずに外す。`package/` と決め打ちしない。
- リンクは展開せず件数を `Reason` に書く。展開先の外を指すパス、大文字と小文字だけが違う名前（区別しないディスクのとき）、長すぎるパス、壊れた書庫は metadata-only にする。node-tar の既定では警告だけで飛ばされるものがあるので、`strict` で読み、書き込み先の判定と書き込みは自分で行う。Windows で使えない名前（`a:b`、`aux.js` など）も metadata-only にする。

**キャッシュの中身と更新**

- 版ごとに、`package.tgz`（検証済み。`--import` で使う）、`registry.json`（レジストリの応答と取得日時）、`tree/`、状態ファイル（完了の印を兼ねる）、`index.md` を残す。Step 3 と 7 で、`@types` の調査結果と import の結果も別のファイルで足す。
- `index.md` は、これらのファイルだけから毎回作り直す。前の `index.md` を読み戻さない。これで、Step 2 の「未対応」や古い解析結果が残らず、オフラインでも作れる。
- Node には標準のファイルロックが無いので、ロックは作らない。代わりに、単独のファイルは一時ファイルに書いてから改名する。同時に更新したときは後から書いたほうが残ってよい。
- 版のディレクトリは `<version>.tmp-<pid>/` に作ってから置く。置き先の扱いは 2 通りに分ける。
  - 開始時からあった古いもの（`integrity` が変わった、metadata-only だった）は、`.old-<pid>` に退避して置き換え、失敗したら戻す。
  - 実行中にほかのプロセスが作った、同じ `integrity` の実体は、そちらを使って自分の分を捨てる。
- metadata-only は実体なしとして扱い、次回も通信して取り直す。
- Windows では改名が一時的に失敗するので、pyinspect の `cache.py` と同じく短く再試行する。

**入口の解決**

- 型定義の入口は、規則を自作せず `typescript` の `ts.resolveModuleName` で決める。`tree/` を仮想の `node_modules/<name>` に見せるホストを渡し、`moduleResolution: NodeNext` で、仮想の `.mts` から `<name>/<サブパス>` を import したときの解決先を使う。解決できなければ `.cts` からの require で試す。
- ホストが見せるのは `tree/` と TypeScript の標準ライブラリだけにする。Step 3 の解析も同じホストを使う。
- 実装（JS）の入口は、`exports` を `node`・`import`・`default` の条件で上から辿り、無ければ `import` を `require` に替えて辿る。`exports` が無ければ `main`、それも無ければ `index.js`。TypeScript は型定義を優先して返すので、こちらは短い関数を書く。
- サブパスの一覧は `exports` のキー。`exports` が文字列か条件だけのときと、無いときは `.` だけ。値が `null` のもの、`*` を含むもの、`.json` は解決しない。

**索引**

- Status に、レジストリの情報を取得した日時（UTC）を `Registry checked` として書く。`--refresh` が要るかの判断に使う。
- 節の順は pyinspect と同じ（Metadata / Status / Recommended paths / Public surface / Large files / File tree）。
- Metadata には版・説明・ライセンス・`engines`・`type`・`bin`・依存（`dependencies`・`peerDependencies`・`optionalDependencies`）・`deprecated`・型定義の有無（同梱 / 無し）・サブパスの一覧を書く。`preinstall`・`install`・`postinstall` があれば、その旨も書く。
- 推奨パスは最大 8 件で、`package.json`・`README*`・`.` の型定義・`.` の実装を必ず候補に入れる。
- Large files の対象は `.js`・`.cjs`・`.mjs`・`.ts`・`.cts`・`.mts`（型定義を含む）。`.map` は対象外。圧縮されたファイル（1 行が極端に長い）には `minified` と書く。行で絞って読めないため。
- `node_modules/`（同梱の依存）は、テストと同じ 1 行に畳む。

**パッケージ**

- `engines.node` は `>=22`（`openrouter-models` と同じ）。実行時の依存は `tar`、入口の解決に使う `typescript`（`~6.0`。理由は Step 3）、`.npminspect.toml` を読む `smol-toml`（Node に標準の TOML パーサーは無い）。版は公開から 7 日以上たったものにする。
- テストは通信しない。`fetch` を差し替え、tarball はテストの中で作る。設定の場所は製品側の解決関数から取り、実際のホームに触らない。

## 計画との差分

- `tar` は 8 系で API が変わっていた。`extract` を使わず、`entries()` で 1 件ずつ読んで `archive.ts` が書き込む。版は、公開から 7 日たった 8.1.9 にした。
- キャッシュの tarball が今も正しいかは、記録した `integrity` との比較ではなく、`package.tgz` を検証し直して決める。後から `integrity` が付いた古い版も取り直さずに済む。
- 型定義は、import で JS しか見つからないときも require で探す。
- Step 3 で使うホストは `layout.ts` の `PackageHost`（パッケージは `/v/node_modules/<name>`、標準ライブラリは `/ts-lib`）。

## ルール更新ポイント

- `tools/npminspect/README.md` に、前提・インストール・出力契約・設定・取得の方針・終了コードを書く。

## 作業単位

- [x] 雛形（マニフェスト・CLI の入口・`--version`・レイヤー設定と `--show-config`）、ワークスペースへの追加、CI のジョブ
- [x] 指定の解釈、メタデータと tarball の取得・検証・展開
- [x] キャッシュ、`--refresh`、オフライン動作
- [x] 入口の解決、索引の生成、README

## 進め方

- **実行主体**: メインエージェント。
- 検証: 単体テストと型検査に加え、`zod`・`@types/node`・`request`（deprecated）・`lodash@1.0.0`（`unpackedSize` なし）・存在しない名前と版で実際に動かす。CI は Ubuntu だけなので、Windows 固有の動き（改名の再試行、パスの区切り、大文字と小文字）は手元で確かめる。
