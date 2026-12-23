---
type: Plan Step
---

# Step 8: `--diff` と `--symbol` の見落としの修正

> [06-skill-and-registration.md](06-skill-and-registration.md) の検証で見つかった課題を直す。Step 7 より先に行う。

## やること

- `--diff`: 公開名が使っている非公開の型の変化を書く。`hono/compress` の `CompressionOptions` に `threshold` が増えたのに `No differences` と出ていた。
- `--symbol`: 実装を辿れず、入口の JavaScript を案内するしかないとき、型定義と対になる `.js` を案内する。`hono` の `Context` で、`dist/context.js` ではなく `dist/index.js` を案内していた。

## 読むべきファイル・実行推奨Grep

**比べる名前の集め方と書式を合わせるため（優先度: 高）**

- `tools/npminspect/src/api.ts` の `Reader`、`src/diff.ts` の `Comparison`
- `tools/npminspect/src/symbol.ts` の `addFromJavaScript`

## 触るファイル

### 変更

- `tools/npminspect/src/` の `api.ts`・`diff.ts`・`program.ts`・`symbol.ts`、`README.md`
- `tools/npminspect/tests/` の `diff.test.ts`・`symbol.test.ts`
- `tools/_plugin/my-tools/skills/inspecting-npm-packages/SKILL.md` — 回避の手順を、直した後の動きに合わせる

## 決定事項・注意点／落とし穴

- 公開名の宣言と、公開クラスのメンバーから型の参照を辿る。どこかの入口で公開されている型に着いたら止まる。その変化は、公開している入口に出るため。
- 非公開の型の追加・削除は書かない。使う側の宣言が必ず変わるので、そちらに出る。書くのは、両方の版にある型の変化だけ。
- 同じ名前の非公開の型（`Options` など）は複数ありうる。使っている公開名が重なるものどうしを組にする。
- 非公開の型は `入口#名前` で引けないので、`Also in` ではなく、使っている公開名を `Used by` に書く。
- `--symbol` の `.js` は案内だけに使い、実装の行としては出さない。隣の `.js` を同名で探す方法は、Step 4 で誤りが多いと分かっているため。

## 検証結果

- `hono` 4.5.0 → 4.6.0 で、`basicAuth`・`bearerAuth`・`compress`・`secureHeaders` のオプションの追加が出た。JSX の属性の変化も出るので、サイズは 20 KB から 37 KB に増えた。`Context` の案内は `dist/context.js` になった。
- `ai` 7.1.17 → 7.1.18 の出力は修正前と同じ。`zod` 3 → 4 と `@types/node` 20 → 22 は上限（48,000 バイト）に収まった。時間は 4 組とも 6 秒以内で、修正前とほぼ同じ。

## ルール更新ポイント

- `README.md` の「`--symbol`」と「`--diff`」を直す。

## 作業単位

- [x] `--diff` の非公開の型
- [x] `--symbol` の案内、スキル

## 進め方

- **実行主体**: メインエージェント。
- 検証: `hono` 4.5.0 と 4.6.0 で、見落としていた 4 つのミドルウェアの変化が出ること。Step 5 で読んだ組（`zod` 3 と 4、`ai` の隣り合うパッチ版、`@types/node` 20 と 22）で、誤検出・時間・サイズが悪くならないこと。
