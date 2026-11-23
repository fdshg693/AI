# Step2 実装結果の詳細

[02-core-package.md](../02-core-package.md) の実装で分かったこと。後続ステップの正本はプラン本文で、ここは参照用。

- 実施日: 2026-11-23

## AA の分解をやめた理由（ユーザー確認済み）

- `ARTIFICIAL_ANALYSIS_API_KEY` で実際に呼んで確かめた。
  - Step1 で調べた `GET /api/v2/data/llms/models` は **410 Gone**。旧 `/api/v2/data/*` は 2026-11-04 に廃止された（移行案内: https://artificialanalysis.ai/data-api/migrate-v2-data ）。
  - 新しい無料のエンドポイント `GET /api/v2/language/models/free` は 200 が返る（4 ページ、1 ページ 200 件、無料枠は 24 時間で 100 リクエスト）。
    - `evaluations` にあるのは `artificial_analysis_intelligence_index` と、領域別指数（finance・legal・engineering など）だけ。OpenRouter の `benchmarks.artificial_analysis` と同じか、それより少ない。`openrouter_api_id` も無い。
  - 評価ごとのスコア（`terminalbench_v4_0` など）が入るのは `GET /api/v2/language/models` で、Pro 限定。無料キーでは **403**（`Language models list requires a Pro subscription`）が返る。
- 結論: AA を無料で呼んでも、OpenRouter に無い情報は増えない。`aa.ts`・`aa-match.ts` は作らず、OpenRouter の領域別指数をスナップショットの `domainIndexes` に入れた。

## 実装の要点

- パッケージ `openrouter-models`。`exports["./core"]` は `src/core/index.ts`。`tsup` は今は `dist/core.js` だけを出し、CLI のエントリは Step3 で足す。
- Node 専用 API の混入は `tsconfig.core.json`（`types: []`・`lib: ES2022`）で検査する。`pnpm typecheck` は全体と core の 2 回を実行する。`fetch` の型は `fetch.ts` の `FetchLike` で、使う範囲だけを持つ。
- スナップショットの型は Step2 の案から次を変えた。
  - `breakdownSource`・`intelligenceBreakdown` を削除し、`domainIndexes?: Record<string, number>` を追加した。中身は `benchmarks.artificial_analysis` の、intelligence 以外で値のあるキー（API のキー名のまま）。
  - `contextLength` を `number | null` にした。
- 価格: ベース値と `overrides[]` のどれかが負なら null にした。overrides の条件（`min_prompt_tokens`・`utc_days`/`utc_start` の時間帯など）は判定しない。DeepSeek の時間帯料金は、高いほうの値になる。
- Pareto: `_rank.js` と `pareto.py` は同じ判定（notWorse かつ strictlyBetter）で、差は無かった。同値の要素は両方残す。`selectPareto` の並びは価格の昇順で、同じ価格なら ID 順。
- `DEFAULT_MIN_INTELLIGENCE` は 20（Step3 の `compare` の既定）。
- テスト: 39 件。fixture `tests/fixtures/models-sample.json` は 2026-11-23 の実レスポンスから選んだ 7 件で、指標なし・overrides・`:free`・`:batch`・`~` エイリアス・ルーター（`-1`）を含む。

## 実データでの確認（2026-11-23、認証なし 1 リクエスト）

- `fetchModels()` は 1 回の取得で 477 件を返した。intelligence があるのは 106 件で、既定のスコープ（variant・エイリアス以外で intelligence あり）に入るのは 65 件。variant は 123 件、ルーターは 8 件。いずれも Step1 の値と一致した。
- 正規化したスナップショットは 150 KB（gzip 前）。Step1 の見積もり 122 KB より大きいのは `domainIndexes` を足したため。
- pnpm install で `pnpm-lock.yaml` の protobufjs の `@types/node` が 20 から 26 に解決し直された。今回の変更とは関係なく、lockfile が元から古かったことによる。
