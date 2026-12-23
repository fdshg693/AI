---
type: Plan Step
---

# Step 5: `--diff`

> [04-symbol.md](04-symbol.md) の続き。

## やること

`npminspect <name>@<版> --diff <別の版>` で 2 つの版を比べ、`temp/npm-inspect/<name>/diff/<旧>..<新>.md` のパスを stdout に出す。

## 読むべきファイル・実行推奨Grep

**比較の規則・上限・注意書きを合わせるため（優先度: 高）**

- `tools/pyinspect/README.md` の「`--diff`」
- `tools/pyinspect/pyinspect_core/diff.py` の `render_diff`・`_member_reports`・`_fit`
- `tools/pyinspect/tests/test_diff.py`

## 触るファイル

### 新規

- `tools/npminspect/src/api.ts`（比べる公開名とメンバーを Worker の中で集める）・`src/diff.ts`・`tests/diff.test.ts`

### 変更

- `tools/npminspect/src/` の `cli.ts`・`inspect.ts`・`surface.ts`・`surface-worker.ts`・`program.ts`・`config.ts`・`cache.ts`・`index-file.ts`・`layout.ts`・`registry.ts`、`README.md`
- `tools/npminspect/package.json` — `semver` と `@types/semver` を追加
- `pnpm-lock.yaml`（アンブレラ） — ポインタの更新と同じコミットに入れる

## 決定事項・注意点／落とし穴

- 版を省略したら latest と比べる。確定した版が同じなら終了コード 2、どちらかがレジストリに無ければ 3 で、何も書かない。`--symbol` との併用は 2。
- 書くのは事実だけ。古い版から新しい版への違いとして書く。並べ替えには `semver` を使う（プレリリースの順序を自作しない）。
- Metadata では、依存 3 種・`engines`・`type`・`bin`・サブパスの増減を比べる。サブパスの削除は、公開名の削除より先に見える位置に書く。
- 公開名はサブパスごとに比べる（`@types/node` のような入口は、サブパスの代わりにモジュール名ごと）。同じ違いが複数のサブパスに出るときは 1 回だけ書き、ほかを `Also in` に添える。
- バンドルされた型定義では、同じ公開名でもファイル名が版ごとに変わる（`index-gE3uGlDW.d.ts`）。場所の違いは数えず、シグネチャだけを比べる。File の増減は、名前に含まれるハッシュを `*` に置き換えてから比べ、`dist/index-*.d.ts` のように書く。
- 値から型だけの公開（`export type`）への変化は、名前が残っていても違いとして書く。実行時に import できなくなるため。
- 実装の場所は比べない。探し方が推定を含み、版ごとにファイル名も変わる。
- シグネチャは空白・コメント・末尾のセミコロンをそろえてから比べる。バンドラーが付ける局所名（`$` や `ToolSet$1` など）の揺れで差が出ることは避けきれないので、Notes に書く。
- 片方だけ型定義がある、`Partial` の入口がある、片方が metadata-only（終了コード 4）、といった条件は Notes に書く。
- 上限は pyinspect と同じ（各 200 件、全体 48,000 バイト）。

## 計画との差分

- 片方の版にしか無いファイルが 1 つだけなら、`*` にせず実際の名前を書く。そのまま開けるため。
- 全体が上限を超えるときは、ファイルの一覧を 40 件に縮める。`hono` と `zod` では、ファイルの一覧が容量の半分を使い、公開名の詳細が消えた。名前だけでも超えるときは、一覧の件数も減らす（pyinspect は超えたまま書く）。
- 名前空間（`zod` の `z` など）の中の名前も 1 段だけ比べる。
- Step 2 で自作した版の並べ替え（`compareVersions`）は、`semver` に置き換えて消した。
- 検証: 計画の 3 組に加え、`@types/node` 20 と 22、`commander` 2 と 12、`lodash` のパッチ版、`date-fns` 3 と 4 の出力を読んだ。`ai` 7.1.17 と 7.1.18 は、公開名の追加 7 件・変更 3 件で、誤検出は無かった。`ReadonlyArray<T>` と `readonly T[]` のような書き方の違いは、変更として出る。

## ルール更新ポイント

- `README.md` に「`--diff`」の節を足す。

## 作業単位

- [x] Metadata・サブパス・ファイルの比較
- [x] 公開名とメンバーの比較、上限、README

## 進め方

- **実行主体**: メインエージェント。
- 検証: `zod` の 3 系と 4 系、`ai` の隣り合うパッチ版（差が少ないはず）、`hono` の 4 系と 5 系で出力を読み、誤検出が目立たないことを確かめる。
