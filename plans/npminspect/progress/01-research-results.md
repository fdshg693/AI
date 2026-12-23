# Step 1 の計測値と試し方

2026-12-24、Windows 11・Node 26.15・pnpm 12.29・`typescript` 6.0.3 / 7.1.2。TypeScript の試作は tarball を仮想の `/v/node_modules/<name>` に見せるホストで動かした。時間は 4〜6 並列で流した値なので目安。

## TypeScript 6.0.3 と 7.1.2

公開名の数（かっこは依存からの再 export）は両方で同じ: `zod` 304、`ai` 577（75）、`hono` 21、`commander` 24。`@types/lodash` の 142 は Windows だけで比べた。

- 7.1.2 は Windows で 102〜228 ms。WSL では 104〜1,436 ms（最初の 1 回だけ遅い）。6.0.3 は 1 パッケージ 0.4〜1.1 秒が多い。
- 容量は 7.1.2 が Windows で 5 MB + 実行ファイル 30 MB、Linux で計 35 MB。6.0.3 は 24 MB。
- 7.1.2 の `createProgram` に渡す設定は数値の enum だけ。文字列を渡すとネイティブ側が panic した。
- 6.0.3 で構文エラーになるファイルは、解析した範囲に無かった（`typescript@7.1.2` 自身の型定義を含む）。

## 公開名と実行時の比較（`.`、値の名前）

| パッケージ                                                    | 静的           | 実行時         | 差の理由                                                                 |
| ------------------------------------------------------------- | -------------- | -------------- | ------------------------------------------------------------------------ |
| `zod`・`commander`・`chalk`・`date-fns`・`lodash-es`・`three` | 同数           | 同数           | なし                                                                     |
| `ai`                                                          | 166 + 依存 75  | 198            | なし（依存の 75 には型も含まれる）                                       |
| `express`（JS だけ）                                          | 4 + 依存 6     | 11             | なし（`default` を含む）                                                 |
| `semver`（JS だけ）                                           | 46             | 47             | なし（`default` を含む）                                                 |
| `react`（JS だけ）                                            | 44             | 47             | `act`・`captureOwnerStack` は開発用のビルドだけにある                    |
| `hono`                                                        | 3              | 2              | `HonoRequest` は `export type`                                           |
| `axios`・`rxjs`・`moment`・`dayjs`                            | 15・173・36・6 | 18・175・42・8 | 型定義に書かれていない内部の名前、`__esModule`、型定義だけにある `Dayjs` |
| `typescript@6.0.3`                                            | 557            | 2,249          | 型定義に無い内部 API                                                     |
| `vue`                                                         | 2              | 172            | `export * from "@vue/runtime-dom"`                                       |
| `lodash`（JS だけ）                                           | 0              | 309            | 即時関数の中で `(freeModule.exports = _)._ = _` と代入する               |

## 実装の場所

- `.d.ts.map`: `ai` 165/166、`rxjs` 173/173、`effect` 6/6。外れは `ai` の 1 件。
- 隣の `.js` の同名の宣言: `hono`・`date-fns`・`@azure/core-util` は全件、`zod` は 252 件中 149 件で複数当たり、`chalk` は 8/14、`commander` 0/11、`axios` 0/15。
- JS の入口を型チェッカーで辿る: `zod` 259/259、`ai` 166/166、`date-fns` 250/250、`commander` 11/11、`semver` 46/46、`typescript` 555/557。0.6〜2.5 秒、173〜460 MB。件数は「宣言に着いた数」で、すべての行を目で確かめたわけではない。`rxjs` は全件が `Object.defineProperty(exports, …)` で、`axios` は `{ AxiosError }` の行で止まった。

## 負荷（全サブパス）

| パッケージ                         | ファイル数 | 時間     | 最大 RSS  |
| ---------------------------------- | ---------- | -------- | --------- |
| 小さいもの（標準ライブラリが大半） | 約 90      | 0.5 秒〜 | 約 190 MB |
| `date-fns`（741 サブパス）         | 839        | 2.0 秒   | 209 MB    |
| `@aws-sdk/client-ec2`（9,794 件）  | 1,223      | 2.5 秒   | 333 MB    |
| `effect`                           | 693        | 2.7 秒   | 424 MB    |
| `three`（JS だけ）                 | 369        | 3.1 秒   | 471 MB    |
| `mermaid`（大きな JS を含む）      | 98         | 4.6 秒   | 759 MB    |

圧縮された `babel.min.js`（2.3 MB）は 1.5 秒・318 MB で、公開名は 0 件だった。上限を 128 MB にすると、子プロセスは終了コード 134、Worker は `ERR_WORKER_OUT_OF_MEMORY` になり、Worker では本体が生き残った。

## `--import` の導入

- `preinstall`・`postinstall` でファイルを書く自作の tarball を入れ、書かれないことを確かめた。
- 依存 `electron-to-chromium@*` は、最新の 1.5.514（3 日前）ではなく 1.5.508（8 日前）が入った。
- 利用者の `.npmrc` とグローバル設定に届かないレジストリを書いても導入できた。専用の `pnpm-workspace.yaml` を置かない対照では、導入が終わらなかった。
- `ai@7.1.18` は、依存 6 件が 7 日未満で導入に失敗した。
