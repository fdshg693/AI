---
type: Plan Step
status: done
---

# Step2: Node（TypeScript）のロジックパッケージ

## やること

- `tools/openrouter/` 直下を 1 つの pnpm パッケージ `openrouter-models` にし、`src/core/` にロジックを TypeScript で書く。
- `core` の範囲:
  - OpenRouter からの取得（パラメータの組み立てを含む）
  - モデルの正規化（スナップショット用の型）
  - variant・`~` エイリアスの除外と、指標を必須にするなどのスコープ
  - 価格（ベース値と `overrides[]` の最大値）
  - Pareto 最適、bucket 分け、プロバイダ一覧の抽出、ID の部分一致検索
  - Artificial Analysis（AA）からの intelligence 構成要素の取得と、OpenRouter のモデルとの照合（任意機能）
- `package.json` の `exports` に `./core` を出し、サイト・Lambda から `workspace:*` で import できるようにする。`bin` は Step3 で足す。
- 既存の Python テストと `_rank.js` の振る舞いを TypeScript のテストに移して固定する。
- Step1 で取ったレスポンスの一部（`~` エイリアス・`:batch`・`-1` 価格・`overrides` を含む数件）をテストの fixture にする。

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
- `tools/openrouter/src/core/fetch.ts`（新規）— グローバル `fetch` での取得。`fetch` の実装を引数で差し替えられるようにし、テストでは HTTP を呼ばない
  - 呼び出しは `GET /api/v1/models?sort=most-popular&limit=1000` の 1 回。`links.next` が null でないとき（または `total_count > data.length` のとき）だけ `offset` を進めて続きを取る
  - CLI 用の絞り込み（`model_authors`・`min_intelligence_index`）も組み立てられるようにする。`min_coding_index` は使わない
- `tools/openrouter/src/core/aa.ts`（新規）— AA Data API（`GET https://artificialanalysis.ai/api/v2/data/llms/models`、`x-api-key`）の取得と、`evaluations` から intelligence の構成要素を取り出す処理。API キーは引数で受け取る（`core` で `process.env` を読まない）
- `tools/openrouter/src/core/aa-match.ts`（新規）— OpenRouter の ID と AA のモデルの照合。作成組織と名前を正規化して突き合わせ、合わないものは手書きの対応表（`aa-aliases.ts` など）で補う。照合できなかった件数は返り値に含める
- `tools/openrouter/src/core/normalize.ts`（新規）— API の 1 件をスナップショット 1 件に変換する。持つ項目は次のとおり（型の案は「決定事項」）
  - id・名前・作成組織
  - 2 種の価格（$/M。負の値は null）
  - `intelligenceIndex`
  - 人気順位（配列の位置＋1）・context length・追加日
  - `isVariant`（`:` を含むか `~` 始まり）・`isRouter`（価格が `-1`）
- `tools/openrouter/src/core/scope.ts` / `pricing.ts` / `pareto.ts` / `bucket.ts` / `search.ts`（新規）
- `tools/openrouter/src/core/index.ts`（新規）— 公開 API の集約
- `tools/openrouter/tests/*.test.ts`（新規）
- `pnpm-workspace.yaml`（変更）— `tools/openrouter` を追加
- `pnpm-lock.yaml`（変更）— `pnpm install` で更新

## 決定事項・注意点／落とし穴

- スナップショットの型（Step1 の調査結果から）:

  ```ts
  type Snapshot = {
    schemaVersion: 1;
    fetchedAt: string;
    totalCount: number;
    breakdownSource?: { fetchedAt: string; matched: number; unmatched: number }; // AA を取れたときだけ
    models: {
      id: string;
      name: string;
      author: string;
      created: number;
      contextLength: number;
      promptPerM: number | null;
      completionPerM: number | null;
      intelligenceIndex: number | null;
      intelligenceBreakdown?: Record<string, number>; // AA の評価キー → スコア。照合できたモデルだけ
      popularityRank: number;
      isVariant: boolean;
      isRouter: boolean;
    }[];
  };
  ```

- 指標は `intelligence_index` だけ。`coding_index`・`agentic_index` は全件 null なので型にも入れない（Step1）。
- `author` は ID の先頭の `~` を除いた `/` より前。`~` 始まりの ID は「最新版を指すエイリアス」（`alias_target` を持つ）で実体と重複するので、`:` 付きと同じく variant として既定のスコープから外す。旧 `is_variant` は `:` しか見ていなかった。
- 価格が `"-1"`（ルーター系の 8 件）は null にし、Pareto と bucket の対象から外す。旧実装の `float()` では負の価格として通っていた。
- AA の評価キー名（v5 の Terminal-Bench 4.0 など）はキーを取得してから実データで確かめる。`core` にはキー名を決め打ちせず、`evaluations` の数値項目を `intelligenceBreakdown` に写し、表示名と intelligence の重みの対応表は 1 か所（`aa.ts`）に置く。
- AA は API キーが無いとき・失敗したときに例外を外へ出さず、「分解なし」の結果を返す。呼び出し側（Lambda・CLI）は分解なしでも本体を出す。

- `exports` の `./core` は `src/core/index.ts` を指す（概要の決定事項）。`core` 内の相対 import は Vite・tsup・tsx のどれでも解決できる書き方（拡張子の扱い）にそろえ、tsconfig の `moduleResolution` を `bundler` にする。
- `core` で `node:*` を import しない（ブラウザで動かす）。tsconfig の `lib` に DOM を入れず `fetch` の型だけ使うなど、Node 専用 API が混ざらない設定にする。
- スナップショット 1 件の型を CLI・サイト・Lambda で共通にする。サイトは API の生レスポンスではなく正規化済みの配列だけを受け取る（転送量の削減と、API 仕様変更の吸収点を `normalize.ts` 1 か所にするため）。
- 価格の単位は $/M tokens に揃え、算出は旧実装どおり「ベース値と `overrides[]` の最大値」。プロバイダ別 `/endpoints` の価格差は見ない（旧 README の制約を引き継ぐ）。
- Pareto の同値の扱い（価格も指標も同じモデルが複数あるとき両方残す）は `_rank.js` の判定（notWorse かつ strictlyBetter で支配）に合わせる。Python 版 `pareto.py` と差があればテストで明示し、どちらに揃えたかを README に書く。
- 旧 Python 2 本は Step3 で削除するまで残す（移植中に挙動を比べられるように）。

## ルール更新ポイント

- `tools/openrouter/README.md`（Step3 で書き直すときに）: `core` は Node 専用 API を使わない、正規化は `normalize.ts` 1 か所、という規約を「ファイル構成」と合わせて書く

## 進め方

- **実行主体**: メインのエージェントが直接進める。
- **TODO化**: 「パッケージ雛形＋workspace 登録」「取得・正規化」「スコープ・価格」「Pareto・bucket・検索」「AA の取得・照合」の 5 TODO。AA の TODO は、ユーザーが AA の API キーを用意してから実データで確かめる。各 TODO でテストを先に移植してから実装する。

## 実行中に判明した変更

- Step1 の結果を反映した: 指標は intelligence だけにし、`~` エイリアスの除外・`-1` 価格の扱い・取得 1 回の方式・AA による分解（`aa.ts`・`aa-match.ts`）を足した。詳細 → [progress/01-research-results.md](progress/01-research-results.md)
- Step2 の実装中（2026-11-23）: AA の分解をやめた（`aa.ts`・`aa-match.ts` は作っていない）。スナップショットの型は `breakdownSource`・`intelligenceBreakdown` の代わりに `domainIndexes?: Record<string, number>` を持ち、`contextLength` は `number | null` にした。下限の既定 `DEFAULT_MIN_INTELLIGENCE` は 20。詳細 → [progress/02-core-results.md](progress/02-core-results.md)
