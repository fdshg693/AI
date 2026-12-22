# Step 1 調査: 棚卸しの詳細

[../01-research-inventory.md](../01-research-inventory.md) の詳細。要約と後続への反映はプラン本文にある。調査日は 2026-12-22。版は変わるので、使う前に取り直す。

## 成果物の分類と、版の決まり方

| 成果物                                                             | 分類     | 版を決めるもの                                                                                                      | テスト・ビルド                                         |
| ------------------------------------------------------------------ | -------- | ------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| `dynamic_prompt`（Cloud Run、公開）                                | デプロイ | **なし**。`uv.lock` をイメージに入れず `uv sync` する。`uv:latest`・`python:3.13-slim` もビルド時点の版             | pytest が CI で動くが、`uv.lock` の版で動く            |
| `dynamic-prompt-admin`（Cloud Run、IAP）                           | デプロイ | 自前の `pnpm-lock.yaml`（`--frozen-lockfile`）                                                                      | テスト 13 ファイル。CI では動かない                    |
| `skills-site` の静的部分                                           | デプロイ | ルートの `pnpm-lock.yaml`                                                                                           | ビルド・検証・テストが CI で動く                       |
| `skills-site` の API                                               | デプロイ | **未確認**。`node_modules` を除いてアップロードするので、Azure 側で入ると見られる。直接依存は 3 つ、すべて `^` 指定 | API 専用のテストは無い                                 |
| `openrouter-site` と更新 Lambda                                    | デプロイ | ルートの `pnpm-lock.yaml`。AWS SDK は Lambda の同梱版                                                               | 型検査・テスト・ビルドが CI で動く                     |
| `tools-site`                                                       | デプロイ | ルートの `pnpm-lock.yaml`                                                                                           | CI はビルドだけ                                        |
| `infra/` の Python 製 Lambda（mailbox・ai-logs・telemetry）        | デプロイ | 依存は標準ライブラリと Lambda 同梱の boto3 だけ。`runtime` が版を決める                                             | テストはあるが CI では動かない。`--with` の版も未指定  |
| `infra/ai-logs` の VM                                              | デプロイ | compose の `image` のタグ                                                                                           | 廃止予定                                               |
| Node 製 CLI の Release（対象は `tools/openrouter` だけ）           | 配布     | ロック無しでビルドするが、**配布物に第三者のコードは入らない**（v0.1.2 の tgz とソースマップで確認）                | 型検査・テストは `openrouter-site.yml` で動く          |
| Python 製 CLI（Release の対象は 11 個。ほかに git から入れるもの） | 配布     | **なし**。wheel は下限だけを持ち、`uv tool install` した時点の最新が入る                                            | pytest が CI で動くが、`uv.lock` の版で動く            |
| 同梱ロックを持つスキル（`web-lookup`・`doc-transcription`）        | 配布     | スキル内の `uv.lock`                                                                                                | テストはあるが、ワークスペース外なので CI では動かない |
| 単体スクリプト 59 個                                               | 配布     | **なし**。依存を持つ 44 個のうち 29 個に、版の指定が無い依存がある                                                  | スクリプト単位の検査は無い                             |
| `agentflow`・`automation`・`issue-to-pr`・`maintenance/scripts`    | 内部     | `uv.lock`                                                                                                           | pytest が CI で動く                                    |
| `playwright-app`・`my-agents`                                      | 内部     | `uv.lock`・`pnpm-lock.yaml`                                                                                         | **テスト無し**                                         |
| `experiments/`・`templates/`                                       | 実験など | マニフェスト無し（`templates/` はスクリプトのヘッダだけ）                                                           | —                                                      |

### 更新しても壊れたことに気づけないもの

- テストが無い: `playwright-app`・`my-agents`・`ai-usage`・`grepapp`・`linear-cli`・`pwq`・`pwdo`（最後の 2 つは型検査の定義だけ）。`run_workspace_tests.py` は、テストが無いメンバーを合格として数える。
- テストはあるが CI で動かない: `aim2`・Cline の `bridge`・`admin-web`・`infra/` 全体・`web-lookup`・`doc-transcription`・`claude-docker`

## 実際に入っている版（ロックと違うもの）

| パッケージ | `uv.lock`（テストに使う版） | 稼働中の `dynamic_prompt`（2026-12-04 のビルドログ） | この端末の `uv tool`（`awsdocs`・`grepapp`・`mslearn`） |
| ---------- | --------------------------- | ---------------------------------------------------- | ------------------------------------------------------- |
| `fastmcp`  | 3.4.6                       | 4.2.6                                                | 4.2.0                                                   |
| `mcp`      | 1.29.0                      | 2.3.0                                                | 2.3.0                                                   |

## 言語・ツール

| 対象      | 指定                                                                                                                                                                                                                                                         |
| --------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Node      | 26: `mise.toml`・devcontainer・`pwq`／`pwdo` の `engines`。24: `tool-release.yml`・`openrouter-site` の Lambda。22: ほかの CI・`admin-web` の Docker・`bridge` の `engines`・更新 Lambda の `tsup` の target。20: SWA の `apiRuntime`、`engines` の下限 4 つ |
| Python    | 3.13.9: `.python-version`。3.14: Lambda と一部の `infra` の justfile。3.13: `dynamic_prompt` の Docker、ruff の target。3.12: `claude-docker`・`archive-exporter` の Docker。下限は 3.11。単体スクリプトは 3.9 が 4 つ、3.10 が 3 つ                         |
| pnpm      | 11.15.0 を 6 か所に書く（`mise.toml`、`package.json` 2 つ、devcontainer、`admin-web` の Dockerfile に 2 回）。`tool-release.yml` は `11`                                                                                                                     |
| uv        | どこも固定していない（`mise.toml` の `latest`、CI の `setup-uv`、devcontainer、Docker の `uv:latest`）。手元に入っているのは 0.11.32、最新は 0.14.0                                                                                                          |
| Terraform | `mise.toml` で 1.15.8。`required_version` は `>= 1.10.0`（4 か所）と `>= 1.5`（1 か所）。`agent-log-archive`・`azure-speech`・VM・`ai-logs/archive` には無い                                                                                                 |
| gh-aw     | 生成物は v0.82.13、最新は v1.4.8。版を宣言する場所が無く、コンパイルした端末の版で決まる                                                                                                                                                                     |

- **そろえるべきもの**: pnpm、CI と手元の Node、`admin-web` の Node。
- **わざと違うもの**: `requires-python`・`engines` の下限（配布先のため）、Lambda の `runtime`（クラウドが対応する版に縛られる）。
- `mise.toml` の `uv = "latest"` に理由の記録は無い（最初の取り込みから）。`latest` でも、入っている版は自動では上がらない。

## GitHub Actions・Terraform プロバイダ・イメージ

| Action                                                     | 使用       | 最新       |
| ---------------------------------------------------------- | ---------- | ---------- |
| `actions/checkout`                                         | v5・v6     | v7         |
| `actions/setup-node`                                       | v4         | v7         |
| `actions/upload-artifact`／`download-artifact`             | v4         | v7／v8     |
| `actions/github-script`                                    | v7         | v9         |
| `configure-pages`／`upload-pages-artifact`／`deploy-pages` | v5／v3／v4 | v6／v5／v5 |
| `astral-sh/setup-uv`                                       | v6         | v10        |
| `pnpm/action-setup`                                        | v4         | v6         |
| `the-pr-agent/pr-agent`                                    | `@main`    | —          |

- `configure-aws-credentials`・`codex-action`・`claude-code-action`・`static-web-apps-deploy` は最新のメジャー。
- `pr-agent.yml` は `@main` の Action に `contents: write` と API キーを渡す。実行された記録は無い。
- プロバイダでメジャーが遅れているのは `google` だけ（7.46.2、最新 8.12.0）。`azurerm` は 5.14.0→5.16.0、`sakura` は 3.12.5→3.17.0。`aws` は 6.75.0 が最新で、`openrouter-site` だけ 6.73.0。
- 固定していないイメージ: `uv:latest`、`google-cloud-cli:emulators`、`litellm:main-stable`。devcontainer の `claude-code`・`codex` も版の指定が無い。
- スキル `claude-code-debugging` の `otel-stack` は `grafana:10.2.3`。Bicep の API バージョンは `2022-09-01` と `2024-04-01`（最新かどうかは未確認）。

## 脆弱性

件数は `pnpm audit`（アドバイザリ数。複数のパッケージにまたがるものは重複して数える）と `pip-audit`（ID の重複を除く）。

| 対象                                     | critical | high | 主なもの                                             | 影響の判断                                                                                                                                                                                            |
| ---------------------------------------- | -------- | ---- | ---------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `skills-site`                            | 2        | 20   | `astro`・`vite`・`undici`・`devalue`                 | 公開しているのは静的ファイルだけ。ビルドの入力は自分のリポジトリの内容                                                                                                                                |
| `skills-site` の API                     | 0        | 0    | —                                                    | 検出なし（ルートのロックの版での結果）                                                                                                                                                                |
| `tools-site`                             | 1        | 15   | `vite`・`axios`                                      | 同じく静的ファイルだけ                                                                                                                                                                                |
| `openrouter-site`                        | 1        | 3    | `vite`・`nanoid`・`source-map-js`                    | 同じく静的ファイルだけ                                                                                                                                                                                |
| 更新 Lambda・`openrouter`・`pwq`・`pwdo` | 0        | 各 2 | `tsup` 経由の `nanoid`・`source-map-js`              | ビルド時だけ                                                                                                                                                                                          |
| `aim2`                                   | 0        | 3    | 上に加えて `zod`                                     | 手元で使う CLI。`zod` の条件は未確認                                                                                                                                                                  |
| Cline の `bridge`                        | 1        | 21   | `cross-spawn`・`axios`・`node-forge`                 | `cross-spawn` は下記。ほかは手元で使う間接依存で、個別の条件は未確認                                                                                                                                  |
| ルートの開発ツール                       | 0        | 8    | `fast-uri`・`js-yaml`                                | 自分のリポジトリの設定だけを読む                                                                                                                                                                      |
| `admin-web`                              | 0        | 4    | `js-yaml` 4.1.1・`dompurify`                         | IAP で管理者 1 人に限定。`js-yaml` は本人が入れた YAML を読むだけ                                                                                                                                     |
| `uv.lock`                                | —        | —    | 12 パッケージに 46 件                                | テストと開発に使う版。**稼働中のものとは違う**                                                                                                                                                        |
| `dynamic_prompt`（稼働中の 79 個）       | —        | —    | —                                                    | **検出なし**                                                                                                                                                                                          |
| `web-lookup`                             | —        | —    | 9 パッケージ。`mcp`・`fastmcp`・`pyjwt` など         | 決まった接続先へのクライアントとして使うので、サーバー側・JWT 検証側の条件には当たらない。`lxml-html-clean`（外部の HTML を扱う）と `certifi`（失効した CA を含む）は関係しうるので、次の更新で上げる |
| `doc-transcription`・`textgraph`         | —        | —    | —                                                    | 検出なし                                                                                                                                                                                              |
| VM                                       | —        | —    | `loki` 3.5.0 に moderate 1、`grafana` 12.4.10 に複数 | どちらも外部に公開していない。外に出ている `caddy` は最新、`collector` は検出なし（0.153.0。最新は 0.167.0）                                                                                          |

### 重点 4 件

| 対象             | 成立する条件                                                           | 結論                                                                                                                                      |
| ---------------- | ---------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `astro`          | 信頼できない AVIF 画像を最適化する                                     | 当てはまらない。画像の最適化を使わず、出力は静的                                                                                          |
| `vite`           | 開発サーバーをネットワークに公開する（`--host`・`server.host`）        | 当てはまらない。どちらも使っていない                                                                                                      |
| `cross-spawn`    | Windows でバッチファイルに信頼できない引数を渡す                       | 当てはまらない。呼ばれるのは `opencode` プロバイダが `opencode` を起動するときだけで、このリポジトリに `opencode` を使う箇所は無い        |
| `fastmcp`・`mcp` | 変換とコンポーネント単位の認可の併用、信頼できない相手のセッションなど | 稼働中は `fastmcp` 4.2.6・`mcp` 2.3.0 で修正済み。`uv.lock` の版でも、該当する認可機能は使っておらず、`/mcp` は許可リストの本人に限られる |

## メジャー更新が残っているもの

| パッケージ    | 今→最新   | 使用箇所（テストを除く）                                                                                     | 止めている理由の記録 |
| ------------- | --------- | ------------------------------------------------------------------------------------------------------------ | -------------------- |
| `openai`      | 2.53→3.74 | 6 ファイル（`playwright-app` 5、`memo` 1）。`playwright-app` にはテストが無い                                | 無し                 |
| `fastmcp`     | 3.4→4.2   | 12 ファイル（`dynamic_prompt` 3、`memo` 4、`web-research` 4、`web-lookup` 1。`web-lookup` のロックは 4.0.3） | 無し                 |
| `mcp`         | 1.29→2.4  | 直接の import は無い（`fastmcp` 経由。検索に掛かる `mcp` は自作モジュール）                                  | —                    |
| `typescript`  | 5.9→7.1   | 7 パッケージ                                                                                                 | 無し                 |
| `@linear/sdk` | 89→104    | 1 ファイル。テスト無し                                                                                       | 無し                 |

ほかにメジャーが遅れているのは `secretlint`・`@astrojs/react`・`js-yaml`・`jsdom`・`tsup`・`dotenv`・`@types/node`。完全固定は `@cline/agents`・`zod`（`bridge`）・`jscpd`・`knip`・`js-yaml`（`admin-web`）・`next-auth`（ベータ版）・`claude-agent-sdk`。

## その他

- `tools/textgraph/uv.lock` は不要と見られる。アンブレラの中では使われず、参照も無く、`uv build` も使わない。使われるのは `tools` だけを clone したときで、同じ条件のほかの CLI は持っていない。

## 調べ方と限界

- 稼働中の版は Cloud Build のログから取った。イメージの OS パッケージは調べていない。
- `skills-site` の API に実際に入っている版と、VM が今も動いているかは確認していない。
- critical 以外のアドバイザリは、1 件ずつではなく、使われる場所（公開・ビルド時・手元）で判断した。
