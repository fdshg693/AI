---
type: Plan
status: planning-research
---

## 実装ステータス

- [ ] [01-research-aws-and-api.md](01-research-aws-and-api.md) — AWS 最安構成と OpenRouter Models API の事前調査
- [ ] [02-core-package.md](02-core-package.md) — Node（TypeScript）のロジックパッケージ（取得・価格・スコープ・Pareto・bucket）
- [ ] [03-cli.md](03-cli.md) — 1 本に統合した CLI（毎回ライブ取得＋簡単な比較）と Python 版の撤去
- [ ] [04-site-app.md](04-site-app.md) — `site/openrouter-site/` の静的サイト（スナップショット JSON を読んで複雑な比較）
- [ ] [05-aws-infra-deploy.md](05-aws-infra-deploy.md) — AWS（S3＋CloudFront＋定期更新 Lambda）の Terraform とデプロイ workflow
- [ ] [06-docs-and-cleanup.md](06-docs-and-cleanup.md) — 参照箇所・SSOT・ドキュメントの更新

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

| 決定 | 理由 |
| ---- | ---- |
| ロジックと CLI を 1 パッケージ `tools/openrouter/`（パッケージ名 `openrouter-models`）にまとめ、`exports` の `./core` サブパスをサイト・Lambda から `workspace:*` で参照する | 依頼の「tools/openrouter はロジック」に沿い、パッケージを増やさずに DRY にできる。pnpm workspace はアンブレラにあり、`site/` と `tools/` の両サブモジュールをまたいで解決できる |
| `exports` の `./core` は TypeScript ソース（`src/core/index.ts`）を直接指す。`dist` を指さない | Vite（サイト）と tsup（Lambda のバンドル）はどちらも TS ソースを読めるので、CI とローカルで「先に `openrouter-models` をビルドする」順序の縛りが要らない。ビルドが要るのは CLI の `bin` だけ |
| `core` は Node 専用 API（`node:*`）を使わず、グローバル `fetch` だけで書く | ブラウザ（サイト）・Lambda・CLI の 3 か所で同じコードを動かすため |
| サイトのキャッシュは「定期実行の Lambda がスナップショット JSON を S3 に書き、CloudFront で配信する」方式を第一候補にする | 訪問者数に関係なく OpenRouter へのリクエストが 1 日数回に固定される。リクエストごとに動くサーバーを持たないので費用もほぼゼロ。OpenRouter 障害時も最後に取れたデータを出せる。Step1 で費用を確認して確定する |
| サイトは Vite＋TypeScript の静的 SPA（フレームワークなし、または最小限）にする | 既存 `model-select` の HTML/JS をほぼ流用でき、ビルド成果物が静的ファイルだけになる。Astro（skills-site）ほどの機能は要らない |
| 独自ドメインは持たず `*.cloudfront.net` で公開する（必要になったら後から足す） | Route 53 のホストゾーン代（月額）とドメイン代を避ける |
| IaC は Terraform（mise で pin 済み）を使い、`site/openrouter-site/infra/` に置く | skills-site が IaC をサイトの隣（`site/skills-site/infra/`）に置いている前例に揃える。Bicep は Azure 専用なので使えない |
| デプロイはアンブレラの `.github/workflows/` から行い、AWS 認証は GitHub OIDC（長期アクセスキーを持たない） | `site/` 単体では `tools/` のパッケージを解決できない（skills-site と同じくアンブレラ前提）。`skill-site.yml`・`tools-site.yml` もアンブレラにある |
| CLI は毎回ライブ取得し、ローカルキャッシュ（旧 `pareto.json`）と設定ファイル（旧 `config.toml`）を持たない。下限などはフラグで渡す | 依頼の「ツール版は都度最新を API で取得＋簡単な比較のみ」。複雑な比較とキャッシュはサイトの責務に寄せる |
| 比較の指標は `intelligence_index`（旧 model-select）と `coding_index`（旧 model-list）の両方を `core` で扱い、CLI は `--metric`、サイトは切り替え UI で選ぶ | 2 CLI で指標が分かれていたのを 1 つに揃えるため |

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
- `site/openrouter-site/infra/*.tf`・`terraform.tfvars.example`
- `.github/workflows/openrouter-site.yml`
- `justfile` のレシピ（`openrouter-site-*`）

### 変更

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
