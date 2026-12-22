---
type: Plan Step
status: implementing-done
---

# Step 1: リポジトリ内の棚卸し

## やること

バージョンを指定している場所を種類ごとに洗い出し、それぞれについて「どれだけ古いか」「上げると何に影響するか」「壊れたことに気づけるか」を調べる。更新はしない。

## 調査観点

### 1. 指定している場所と、その正本

| 種類               | 主な場所                                                                                                                                                               |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 言語・ツール       | `mise.toml`、`.python-version`、`requires-python`、`engines`、`packageManager`、`[tool.ruff] target-version`、ワークフローの `NODE_VERSION`、`.devcontainer/`          |
| クラウドの実行環境 | Terraform の `runtime`（Lambda）、`staticwebapp.config.json` の `apiRuntime`、Cloud Run の Dockerfile                                                                  |
| Python の依存      | `uv.lock` と各 `pyproject.toml`、ワークスペース外の `uv.lock`（`web-lookup`・`doc-transcription`）、`infra/` の `requirements.txt`                                     |
| npm の依存         | `pnpm-lock.yaml` と各 `package.json`、独立した `mcps/dynamic_prompt/admin-web/pnpm-lock.yaml`                                                                          |
| 単体スクリプト     | `# /// script` の `requires-python` と依存（`.py` が 59 個。版の指定が無いものが多い）                                                                                 |
| コマンドの中の指定 | `infra/*/justfile` の `--python`・`--with`、`workflow/claude-docker/Dockerfile` の `claude-agent-sdk`、`.devcontainer/Dockerfile` の CLI、`tool-release.yml` の pnpm   |
| その他             | Dockerfile の `FROM` と `COPY --from`、compose の `image`、GitHub Actions の `uses`、Terraform の `required_version` とプロバイダ、Bicep の API バージョン、gh-aw 本体 |

- 公開・配布する成果物ごとに、版がどのロックファイルで決まるか、または決まらないか。`dynamic_prompt`（Cloud Run）・Node 製 CLI の配布物・`skills-site` の API・`uv tool install` で入れる CLI を必ず見る。
- `latest` や `@main` のように、固定されていない指定はどれか（`uv:latest` のイメージ、`pr-agent.yml` など）。
- 同じ版を複数の場所に書いているものはどれか。そろえるべきものと、わざと変えているもの（配布先の下限など）を分ける。
- `mise.toml` の `uv` だけが `latest` なのは意図したものか。
- `tools/textgraph/uv.lock` はワークスペースのメンバーなのに独自のロックを持つ。必要か。

### 2. 脆弱性が実際に影響するか

- critical と high を、観点 3 の分類（配布物・デプロイ物・内部用・実験）ごとに分ける。
- ロックファイルで版が決まらない成果物は、`uv.lock` の検査では分からない。デプロイ済みのイメージや公開済みの配布物に入っている版を調べる。
- 最初に次の 4 つを見る。
  - `astro`: `skills-site` は `output: "static"`。アドバイザリの条件（AVIF 画像の最適化）に当てはまるか
  - `vite`: 開発サーバーを外部に公開する使い方をしているか
  - `cross-spawn`: `agentflow` の Cline 連携で、Windows のバッチファイルを起動するか
  - `fastmcp`・`mcp`: 公開中の `mcps/dynamic_prompt` に影響するか
- `admin-web` とワークスペース外のロックは、個別に検査する。
- `infra/ai-logs` の VM（Caddy・Collector・Loki・Grafana）は廃止予定だが、まだ残っている間は脆弱性の確認に含める。

### 3. 上げたときの影響と、確かめる手段

- 配布物・デプロイ物・リポジトリ内部用・実験の 4 つに分ける。
- それぞれに、自動テスト・ビルド・型検査のどれがあり、CI で動いているか。無いものは「更新しても壊れたことに気づけない」として印を付ける。
- メジャー更新が残っている主なもの（`openai`・`mcp`・`fastmcp`・`typescript`・`@linear/sdk`）について、使っている箇所の数と、わざと止めている理由の有無。

### 4. 対象から外すもの

- 上流ドキュメントの写し（`**/output/**`）、`plans/`・検証記録の中の版、gh-aw の生成物（`*.lock.yml` と `agentics-maintenance.yml`。生成元の gh-aw の版は対象に含める）
- 廃止予定の `infra/ai-logs/docker/` と VM 用の Terraform の、版の更新（[ai-logs-serverless の Step 5](../ai-logs-serverless/05-cutover-and-retire.md)。脆弱性の確認は観点 2 のとおり行う）
- `templates/` とスキル本文に書かれた版の例は、対象にするかどうかを判断材料とともに Step 3 に回す

## 読むべきファイル・実行するコマンド

- 構成: [repo-layout](../../maintenance/docs/repo-layout.md)、[uv-workspace](../../maintenance/docs/uv-workspace.md)、[gh-actions-lifecycle](../../maintenance/docs/gh-actions-lifecycle.md)
- テストの実行範囲: `.github/workflows/umbrella-check.yml`、`maintenance/scripts/check/run_workspace_tests.py`
- ファイルの一覧は `git ls-files --recurse-submodules` から作る（Junction を辿らない）
- 古さ: `pnpm outdated -r`、`uv lock --upgrade --dry-run`、`mise outdated`
- 脆弱性: `pnpm audit`、`uv export` の結果を `pip-audit` に渡す
- ロックファイルを書き換えないコマンドだけを使い、終わったら `git status` で変更が無いことを確かめる

## 調査結果

2026-12-22 に調査。一覧表と根拠は [progress/01-inventory.md](progress/01-inventory.md)。

- **公開中のものから実際に突ける脆弱性は見つからなかった。** critical の `astro`・`vite`・`cross-spawn` は、どれも成立する条件に当てはまらない。`fastmcp`・`mcp` は、稼働中の版では修正済み。
- **テストした版と動いている版が違う。** `dynamic_prompt` のテストは `uv.lock` の `fastmcp` 3.4.6 で動くが、公開中のサービスは 4.2.6 で動いている。`uv tool install` で入れた CLI も同じ。`uv.lock` の検査や更新だけでは、これらの安全も動作も確かめられない。
- **Node 製 CLI の配布物は問題ない。** 対象は `tools/openrouter` だけで、配布物に第三者のコードが入らない。
- **更新しても壊れたことに気づけないものが多い。** 7 つはテストが無く、`aim2`・`bridge`・`admin-web`・`infra/`・同梱ロックを持つスキル・`claude-docker` は、テストがあっても CI で動かない。
- **版を固定していない指定がある。** `uv` はどこも固定していない。単体スクリプト 59 個のうち 29 個に、版の指定が無い依存がある。`pr-agent.yml` は `@main` の Action に書き込み権限と API キーを渡す。
- **そろえるべき重複**は pnpm（6 か所）と Node（手元 26、CI 22・24、`admin-web` 22）。`requires-python`・`engines` の下限と Lambda の `runtime` は、違っていてよい。
- **メジャー更新を止めている理由の記録は無い。** `openai`・`fastmcp`・`typescript`・`@linear/sdk` は、単に上げていないだけと見られる。`mcp` は `fastmcp` に付いて上がる。
- GitHub Actions は 10 個でメジャーが遅れ、gh-aw は v0.82.13（最新は v1.4.8）で版の宣言が無い。Terraform のプロバイダでメジャーが遅れているのは `google` だけ。
- `mise.toml` の `uv = "latest"` に理由の記録は無い。`tools/textgraph/uv.lock` は不要と見られる。
- **未確認**: `skills-site` の API に実際に入っている版、VM が今も動いているか、イメージの OS パッケージ。

### 後続への反映

- [00-overview.md](00-overview.md) の「今わかっていること」を直し、[03-proposal.md](03-proposal.md) に「Step 1 からの前提」を足した。

## 進め方

- **実行主体**: 一覧作りと使用箇所の数え上げは読み取り専用のサブエージェントに任せてよい。脆弱性の影響の判断はメインが行う。
- **TODO化**: 「成果物の分類と、版の決まり方」「脆弱性の影響（観点 2）」「残り」の順に 3 TODO。公開中のものに影響すると分かったら、その時点でユーザーに知らせる。
