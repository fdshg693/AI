---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-aws-and-api.md](01-research-aws-and-api.md) — AWS 最安構成と OpenRouter Models API の事前調査
- [x] [02-core-package.md](02-core-package.md) — Node（TypeScript）のロジックパッケージ（取得・価格・スコープ・Pareto・bucket）
- [x] [03-cli.md](03-cli.md) — 1 本に統合した CLI（毎回ライブ取得＋簡単な比較）と Python 版の撤去
- [x] [04-site-app.md](04-site-app.md) — `site/openrouter-site/` の静的サイト（スナップショット JSON を読んで複雑な比較）
- [x] [05-aws-infra-deploy.md](05-aws-infra-deploy.md) — AWS（S3＋CloudFront＋定期更新 Lambda）の Terraform とデプロイ workflow
- [x] [06-docs-and-cleanup.md](06-docs-and-cleanup.md) — 参照箇所・SSOT・ドキュメントの更新

# tools/openrouter の Node 化とサイト化 実装プラン - 概要

## 要件

- `tools/openrouter/` の 2 CLI（Python の `model-list`・`model-select`）を、Node（TypeScript）の 1 CLI に置き換える。CLI は毎回 OpenRouter API からライブ取得し、一覧・検索・簡単な比較（表の Pareto）だけを持つ。HTML レポート生成とローカルキャッシュは CLI から外す。
- 同じモデル選定をサイトとしても使えるようにする。サイトは取得結果をキャッシュ（定期更新のスナップショット）して OpenRouter への無駄なリクエストを増やさず、複雑な比較（bucket 分け・Pareto・プロバイダ絞り込み・散布図・複数モデル並べ比較など）を担う。
- ロジック（取得・価格算出・スコープ・Pareto・bucket）は `tools/openrouter/` に 1 か所だけ置き、CLI・サイト・定期更新処理が共有する（DRY）。サイトの構成は `site/` に置く。
- サイトは AWS にデプロイし、コストは極力ゼロに近づける。

## 実装ステップ

1. [01-research-aws-and-api.md](01-research-aws-and-api.md) — AWS の最安構成（CloudFront の料金プラン・無料枠、Lambda＋EventBridge Scheduler、Terraform state の置き場、GitHub OIDC）と、OpenRouter Models API の現行仕様（クエリ・フィールド・レート制限）を確認する
2. [02-core-package.md](02-core-package.md) — `tools/openrouter/` を 1 つの pnpm パッケージにし、ブラウザでも Node でも動くロジック（`core` サブパス export）を TypeScript で書く。既存 Python と `_rank.js` の振る舞いをテストで固定して移植する
3. [03-cli.md](03-cli.md) — `openrouter-models` CLI（サブコマンド `list` / `providers` / `compare`）を作り、Python の `model-list`・`model-select` を削除する
4. [04-site-app.md](04-site-app.md) — `site/openrouter-site/` に Vite＋TypeScript の静的サイトを作る。データはスナップショット JSON（`data/models.json`）だけを読み、比較はブラウザ内で `core` を使って計算する
5. [05-aws-infra-deploy.md](05-aws-infra-deploy.md) — `site/openrouter-site/infra/`（Terraform）で S3・CloudFront・定期更新 Lambda・予算アラート・GitHub OIDC ロールを作り、アンブレラの GitHub Actions からデプロイする
6. [06-docs-and-cleanup.md](06-docs-and-cleanup.md) — README・`tools/README.md`・`maintenance/docs/`・SSOT yaml・workspace 定義の参照を新構成に揃える

Step2 は Step1 の API 調査結果、Step5 は Step1 の AWS 調査結果を前提にする。Step3 と Step4 は Step2 完了後に並行できる。Step5 は Step4 のビルド成果物の形（`dist/` と `data/models.json` のパス）が決まってから着手する。

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                       | 理由                                                                                                                                                                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ロジックと CLI を 1 パッケージ `tools/openrouter/`（パッケージ名 `openrouter-models`）にまとめ、`exports` の `./core` サブパスをサイト・Lambda から `workspace:*` で参照する                                                                               | 依頼の「tools/openrouter はロジック」に沿い、パッケージを増やさずに DRY にできる。pnpm workspace はアンブレラにあり、`site/` と `tools/` の両サブモジュールをまたいで解決できる                                                                                                                            |
| `exports` の `./core` は TypeScript ソース（`src/core/index.ts`）を直接指す。`dist` を指さない                                                                                                                                                             | Vite（サイト）と tsup（Lambda のバンドル）はどちらも TS ソースを読めるので、CI とローカルで「先に `openrouter-models` をビルドする」順序の縛りが要らない。ビルドが要るのは CLI の `bin` だけ                                                                                                               |
| `core` は Node 専用 API（`node:*`）を使わず、グローバル `fetch` だけで書く                                                                                                                                                                                 | ブラウザ（サイト）・Lambda・CLI の 3 か所で同じコードを動かすため                                                                                                                                                                                                                                          |
| サイトのキャッシュは「定期実行の Lambda がスナップショット JSON を S3 に書き、CloudFront で配信する」方式を第一候補にする                                                                                                                                  | 訪問者数に関係なく OpenRouter へのリクエストが 1 日数回に固定される。リクエストごとに動くサーバーを持たないので費用もほぼゼロ。OpenRouter 障害時も最後に取れたデータを出せる。Step1 で費用を確認して確定する                                                                                               |
| サイトは Vite＋TypeScript の静的 SPA（フレームワークなし、または最小限）にする                                                                                                                                                                             | 既存 `model-select` の HTML/JS をほぼ流用でき、ビルド成果物が静的ファイルだけになる。Astro（skills-site）ほどの機能は要らない                                                                                                                                                                              |
| 独自ドメインは持たず `*.cloudfront.net` で公開する（必要になったら後から足す）                                                                                                                                                                             | Route 53 のホストゾーン代（月額）とドメイン代を避ける                                                                                                                                                                                                                                                      |
| IaC は Terraform（mise で pin 済み）を使い、`site/openrouter-site/infra/` に置く                                                                                                                                                                           | skills-site が IaC をサイトの隣（`site/skills-site/infra/`）に置いている前例に揃える。Bicep は Azure 専用なので使えない                                                                                                                                                                                    |
| デプロイはアンブレラの `.github/workflows/` から行い、AWS 認証は GitHub OIDC（長期アクセスキーを持たない）                                                                                                                                                 | `site/` 単体では `tools/` のパッケージを解決できない（skills-site と同じくアンブレラ前提）。`skill-site.yml`・`tools-site.yml` もアンブレラにある                                                                                                                                                          |
| CLI は毎回ライブ取得し、ローカルキャッシュ（旧 `pareto.json`）と設定ファイル（旧 `config.toml`）を持たない。下限などはフラグで渡す                                                                                                                         | 依頼の「ツール版は都度最新を API で取得＋簡単な比較のみ」。複雑な比較とキャッシュはサイトの責務に寄せる                                                                                                                                                                                                    |
| 比較の指標は `intelligence_index` の 1 本にする。CLI の `--metric` とサイトの指標切り替えは作らない                                                                                                                                                        | Step1 の調査で、`coding_index`・`agentic_index` が全モデルで null だった（キーだけ残っている）。`engineering_index` は intelligence との相関が 0.996 で、2 本目にする意味が無い（ユーザー確認済み）                                                                                                        |
| intelligence の構成要素（Terminal-Bench など）への分解はやめる。代わりに OpenRouter が返す AA の領域別指数（`engineering_index`・`cyber_index` など）をスナップショットの `domainIndexes` に入れる。AA の API は呼ばない（Step2 で変更、ユーザー確認済み） | AA の旧 `/api/v2/data/*` は 2026-11-04 に廃止。新 API の無料枠（`/api/v2/language/models/free`）は OpenRouter と同じ合計値・領域別指数しか返さず、評価ごとのスコアは Pro 限定（無料キーは 403）。OpenRouter のデータには AA 由来の値が入っているので、サイトの「Artificial Analysis 由来」の帰属表示は残す |
| CloudFront は従量課金の常時無料枠で使い、定額 Free プランは使わない                                                                                                                                                                                        | 定額プランは WAF の関連付けが必須で、アカウントの条件もある。この規模なら常時無料枠（月 1 TB・1,000 万リクエスト）に収まる。見積もりは月 $0.00〜0.01（Step1）                                                                                                                                              |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/openrouter/package.json` / `tsconfig.json` / `tsup.config.ts`
- `tools/openrouter/src/core/*.ts`（取得・価格・スコープ・Pareto・bucket・型）
- `tools/openrouter/src/cli/*.ts`
- `tools/openrouter/tests/*.test.ts`
- `tools/openrouter/AGENTS.md` / `CLAUDE.md`
- `site/openrouter-site/`（`package.json`・`index.html`・`src/`・`vite.config.ts`・`AGENTS.md`/`CLAUDE.md`/`README.md`）
- `site/openrouter-site/refresher/`（定期更新 Lambda）
- `site/openrouter-site/infra/*.tf`・`terraform.tfvars.example`・`infra/bootstrap/`（state バケット）
- `.github/workflows/openrouter-site.yml`
- `justfile` のレシピ（`openrouter-site-*`）

### 変更

- `skills/plugins/topics/skills/openrouter-docs/references/models-pricing-benchmarks.md`（Step6。Step1 で分かった API の現状に合わせる）
- `tools/openrouter/README.md`（2 CLI の索引 → 1 CLI の README に書き直し）
- `pnpm-workspace.yaml`（`tools/openrouter`・`site/openrouter-site`・`site/openrouter-site/refresher` を追加）
- `pnpm-lock.yaml`（workspace を足すたびに `pnpm install` で更新。既存サイトの CI は `--frozen-lockfile`）
- `pyproject.toml` / `uv.lock`（workspace メンバーから `tools/openrouter/model-*` を外す）
- `registry/local-configs.yaml`（`model-select/config.toml` の宣言を削除、Terraform の `terraform.tfvars` を追加）
- `tools/README.md`、`site/AGENTS.md`、`site/README.md`
- `maintenance/docs/tools-directory-layout.md`、`maintenance/docs/skill-tool-relations.md`
- `tools/llm/aim/README.md`（model-select へのリンク）

### 削除

- `tools/openrouter/model-list/`、`tools/openrouter/model-select/`

## ルール更新ポイント

- `tools/openrouter/README.md`（Step3, 書き直し）: 1 CLI の使い方、`core` をサイトと共有していること、`core` に Node 専用 API を入れない規約
- `site/openrouter-site/AGENTS.md`（Step4・5, 新規）: データはスナップショットだけを読む（ブラウザから OpenRouter を直接叩かない）、ロジックは `tools/openrouter` の `core` に書く、デプロイと費用の前提
- `site/AGENTS.md`（Step6, 変更）: 「このフォルダの責務」に `openrouter-site/` を追加
- `maintenance/docs/repo-layout.md`（Step6, 変更）: `site/` のパッケージが `tools/` のパッケージに `workspace:*` で依存する初めての形であること。サブモジュール単体では解決できず、両方のポインタをそろえてコミットする必要があること
- `maintenance/docs/tools-directory-layout.md`（Step6, 変更）: `openrouter/` の説明と「パッケージ+tests/」の例を Node 版に差し替え

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- **コミット**: `tools/`・`site/` はサブモジュール。各ステップの終わりにサブモジュール内でコミットし、アンブレラでポインタを更新する 2 段階で行う（`maintenance/plugin/skills/committing/SKILL.md`）。
- **AWS への実適用**（Step5 の `terraform apply`）は費用・公開を伴うため、実行前にユーザーの確認を取る。

## ユーザー確認済みの決定（2026-11-23）

- CLI の名前は `openrouter-models`。
- CLI は `registry/repo-tools.yaml` に登録し、tools-site とリリース（`release: true`）の対象にする（Step6）。
- スナップショットは 6 時間ごとに更新する。カタログ全件を保存し、サイトの初期表示は 9 系統に絞る。
- Terraform state は S3 backend に置く。ロック方式（S3 ネイティブロック）と state バケットの作り方は Step1 で確かめる。

## 実行中に判明した変更

- Step1（2026-11-23）: 比較の指標を `intelligence_index` の 1 本にし、AA API による分解を任意機能として足した。CloudFront は定額プランではなく常時無料枠を使う。反映先は「主要な決定事項」と Step2〜6。詳細 → [progress/01-research-results.md](progress/01-research-results.md)
- Step2（2026-11-23）: AA API による分解をやめ、OpenRouter の領域別指数（`domainIndexes`）に置き換えた（AA の無料枠では評価ごとのスコアが取れないため）。`aa.ts`・`aa-match.ts`・`ARTIFICIAL_ANALYSIS_API_KEY`・SSM のキーは不要になった。反映先は「主要な決定事項」と Step3〜5。詳細 → [progress/02-core-results.md](progress/02-core-results.md)
- Step3（2026-11-23）: `compare --domains` は値を省けば全領域、カンマ区切りで領域を選ぶ形にした。AA 由来の表示は `compare` の表で常に出す。詳細 → [03-cli.md](03-cli.md) の「実行中に判明した変更」
- Step4（2026-11-23）: ローカルのスナップショットは `.local-data/` に置き、Vite のサーバーだけが配る（`dist/` に `data/` を入れないため）。並べ比較はタブにした。core に `domains.ts`・`filterByText` を足した。Step5 が前提にする成果物は `site/openrouter-site/dist/`（`index.html`＋`assets/`、相対パス）。詳細 → [04-site-app.md](04-site-app.md) の「実行中に判明した変更」
- Step5（2026-11-23）: 1 バケットを CloudFront の 2 オリジン（`site/` を origin_path に持つものと prefix なし）で出す形にした。デプロイ処理は `site/openrouter-site/scripts/deploy.sh` にまとめ、workflow と `just openrouter-site-deploy` が共有する。backend の bucket はアカウント ID を含むので `infra/backend.hcl`（gitignore）で渡す。AWS に適用済みで、公開 URL は https://d36nsp4c98enq3.cloudfront.net/ 。Step6 では `site/AGENTS.md` などにこの URL と refresher を載せる。詳細 → [05-aws-infra-deploy.md](05-aws-infra-deploy.md) の「実行中に判明した変更」
- Step6（2026-11-23）: AI-tools の `tool-release.yml` が uv 専用だったので Node 分岐（`pnpm pack` の tarball を添付）を足してから、`openrouter-models` を `release: true` で登録した。詳細 → [06-docs-and-cleanup.md](06-docs-and-cleanup.md) の「実行中に判明した変更」
