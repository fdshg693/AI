---
type: Plan Step
status: planning-breakdown
---

# Step2: Node（TypeScript）のロジックパッケージ

## やること

- `tools/openrouter/` 直下を 1 つの pnpm パッケージ `openrouter-models` にし、`src/core/` にロジックを TypeScript で書く。
- `core` の範囲: OpenRouter からの取得（パラメータ組み立てを含む）、モデルの正規化（スナップショット用の型）、variant 除外・指標必須などのスコープ、価格（ベース値と `overrides[]` の最大値）、Pareto 最適、bucket 分け、プロバイダ一覧の抽出、ID 部分一致検索。
- `package.json` の `exports` に `./core` を出し、サイト・Lambda から `workspace:*` で import できるようにする。`bin` は Step3 で足す。
- 既存の Python テストと `_rank.js` の振る舞いを TypeScript のテストに移して固定する。

## 読むべきファイル

### 移植元のロジック（優先度高）

- `tools/openrouter/model-list/model_list/pareto.py` / `pricing.py` / `fetch.py` — Pareto・価格・取得・ID 検索・作成組織の抽出
- `tools/openrouter/model-select/model_select/scope.py` / `pricing.py` — 下限フィルタと variant 除外（model-list との重複箇所を 1 つにまとめる）
- `tools/openrouter/model-select/model_select/templates/js/_rank.js` — bucket 分けと bucket 内 Pareto（サイトで使う形の正本）
- 各 `tests/test_*.py` — 移植後のテストケースの元

### パッケージの形の前例

- `tools/llm/aim2/package.json` / `tsconfig.json` / `tsup.config.ts` — tsup ビルド、`node --import tsx --test` のテスト、`engines`
- `tools/linear-cli/package.json` — 小さい Node CLI の最小構成

### 実行推奨 Grep

- `rg -n "overrides" tools/openrouter` — 価格の最大値算出が 2 か所に重複していることの確認
- `rg -n "DEFAULT_PROVIDERS|MODEL_AUTHORS" tools/openrouter` — 9 系統の定義の重複

## 触るファイル

- `tools/openrouter/package.json`（新規）— `name: openrouter-models`、`type: module`、`exports`（`./core`）、scripts（`build`/`test`/`typecheck`）
- `tools/openrouter/tsconfig.json` / `tsup.config.ts`（新規）
- `tools/openrouter/src/core/types.ts`（新規）— API レスポンスの必要部分とスナップショット 1 件の型、スナップショット全体（`generatedAt`・`models`）の型
- `tools/openrouter/src/core/fetch.ts`（新規）— グローバル `fetch` での取得。`fetch` 実装を引数で差し替え可能にしてテストで HTTP を呼ばない
- `tools/openrouter/src/core/normalize.ts`（新規）— API の 1 件 → スナップショット 1 件（作成組織・2 種の価格・2 種の指標・人気順位・context length・追加日）
- `tools/openrouter/src/core/scope.ts` / `pricing.ts` / `pareto.ts` / `bucket.ts` / `search.ts`（新規）
- `tools/openrouter/src/core/index.ts`（新規）— 公開 API の集約
- `tools/openrouter/tests/*.test.ts`（新規）
- `pnpm-workspace.yaml`（変更）— `tools/openrouter` を追加
- `pnpm-lock.yaml`（変更）— `pnpm install` で更新

## 決定事項・注意点／落とし穴

- `exports` の `./core` は `src/core/index.ts` を指す（概要の決定事項）。`core` 内の相対 import は Vite・tsup・tsx のどれでも解決できる書き方（拡張子の扱い）にそろえ、tsconfig の `moduleResolution` を `bundler` にする。
- `core` で `node:*` を import しない（ブラウザで動かす）。tsconfig の `lib` に DOM を入れず `fetch` の型だけ使うなど、Node 専用 API が混ざらない設定にする。
- スナップショット 1 件の型を CLI・サイト・Lambda で共通にする。サイトは API の生レスポンスではなく正規化済みの配列だけを受け取る（転送量の削減と、API 仕様変更の吸収点を `normalize.ts` 1 か所にするため）。
- 価格の単位は $/M tokens に揃え、算出は旧実装どおり「ベース値と `overrides[]` の最大値」。プロバイダ別 `/endpoints` の価格差は見ない（旧 README の制約を引き継ぐ）。
- Pareto の同値の扱い（価格も指標も同じモデルが複数あるとき両方残す）は `_rank.js` の判定（notWorse かつ strictlyBetter で支配）に合わせる。Python 版 `pareto.py` と差があればテストで明示し、どちらに揃えたかを README に書く。
- 旧 Python 2 本は Step3 で削除するまで残す（移植中に挙動を比べられるように）。
- Step1 の調査で API のフィールド名やクエリが変わっていたら、ここの型と取得関数を調査結果に合わせる。

## ルール更新ポイント

- `tools/openrouter/README.md`（Step3 で書き直すときに）: `core` は Node 専用 API を使わない、正規化は `normalize.ts` 1 か所、という規約を「ファイル構成」と合わせて書く

## 進め方

- **実行主体**: メインのエージェントが直接進める。
- **TODO化**: 「パッケージ雛形＋workspace 登録」「取得・正規化」「スコープ・価格」「Pareto・bucket・検索」の 4 TODO。各 TODO でテストを先に移植してから実装する。
