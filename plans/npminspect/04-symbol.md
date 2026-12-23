---
type: Plan Step
---

# Step 4: `--symbol`

> [03-public-surface.md](03-public-surface.md) の続き。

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
- 実装の場所は、型定義の行の次に `パス:開始行-終了行: implementation of <名前>` として出す。行の形は定義と同じで、行が増えることだけが pyinspect との意図した差（README に書く）。上限の件数には数えない。使う根拠は Step 1 で確かめたものだけにし、確かでなければ出さずに stderr で「実装は `<入口の .js>` を Grep する」と案内する。
- 上限は 50 件・シグネチャ 1,000 文字。一致なしは終了コード 6、実体なしは 4 で、どちらも stdout は空。`--diff` とは同時に使えない（終了コード 2。Step 5 で足す）。

## ルール更新ポイント

- `README.md` に「`--symbol`」の節を足す。

## 作業単位

- [ ] 公開名・非公開の宣言・メンバー（継承を含む）の検索と出力
- [ ] 実装の場所と README

## 進め方

- **実行主体**: メインエージェント。
- 検証: `zod` の `ZodString.min`、`ai` の `generateText`、`hono` の `Hono.get`（継承・プロパティ）、`commander` の `Command.option` で、出た行を実際に読んで確かめる。
