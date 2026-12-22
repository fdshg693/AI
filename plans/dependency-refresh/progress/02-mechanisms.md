# Step 2 調査: 期限の情報源と更新の仕組みの詳細

[../02-research-mechanisms.md](../02-research-mechanisms.md) の詳細。要約と後続への反映はプラン本文にある。確認日はすべて 2026-12-22。期限と対応状況は変わるので、使う前に取り直す。

「実装」は公開リポジトリの `main` のソースを読んだだけで、動かしてはいない。「試した」は、手元でロックファイルを書き換えずに実行したもの。

## サポート期限

### 機械的に取れるもの

`https://endoflife.date/api/v1/products/<name>/` は認証無しで JSON を返す。`eolFrom`（終了日）・`isEol`・`latest` を使える。

| 対象       | 取得               | 今使っている系列の終了日                                                                                                      |
| ---------- | ------------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| Node       | できる             | 20: 2026-04-30（終了済み）、22: 2027-04-30、24: 2028-04-30、26: 2029-04-30                                                    |
| Python     | できる             | 3.9: 2025-10-31・3.10: 2026-10-01（どちらも終了済み）、3.11: 2027-10-31、3.12: 2028-10-31、3.13: 2029-10-31、3.14: 2030-10-31 |
| Terraform  | できる（注意あり） | 1.15: 2026-10-21（終了済み）。1.16 と 1.17 は `eolFrom` が空                                                                  |
| pnpm       | できる             | 11: 2027-04-30。最新の系列は 12                                                                                               |
| AWS Lambda | できる             | `eoasFrom` が廃止日、`eolFrom` が関数の更新を止める日に当たる（下の表の公式の日付と一致）                                     |
| 無いもの   | 404                | uv、mise、Azure Static Web Apps、Azure Functions、Cloud Run、astro、fastmcp、ruff                                             |

- Terraform は終了日が前もって分からない。過去の系列には日付が入っているので、「あと何か月」ではなく「終了済みか」「最新から何系列遅れているか」で判断する必要がある。
- ライブラリには、ほぼ終了日の情報が無い。

### クラウドの実行環境

| 環境                              | 使っている版      | 公式の期限                                                                                     | 言語の終了日とのずれ                         |
| --------------------------------- | ----------------- | ---------------------------------------------------------------------------------------------- | -------------------------------------------- |
| AWS Lambda                        | `nodejs24.x`      | 廃止 2028-04-30、作成停止 2028-06-01、更新停止 2028-07-01                                      | 廃止日は同じ                                 |
| AWS Lambda                        | `python3.14`      | 廃止 2029-06-30、作成停止 2029-07-31、更新停止 2029-08-31                                      | 言語（2030-10-31）より 1 年以上早い          |
| Azure Static Web Apps の API      | `node:20`         | 対応表の終了日は空欄。選べる Node は 22 が最新                                                 | 言語は終了済みなのに、表からは分からない     |
| Azure Functions（参考。上の土台） | —                 | 対応表は Node 22（2027-04-30）・24・26 だけで、20 は載っていない。終了後も動くが、修正の対象外 | 言語の終了日に合わせている                   |
| Cloud Run                         | 自前の Dockerfile | 期限の表はソースからのデプロイ・関数用のランタイムのもの。自前のイメージの中身は自分で管理する | イメージに入れた言語の終了日だけを見ればよい |

- **Static Web Apps の API を Node 22 に上げても、2027-04-30 で終了する。** 公式の対応表に Node 24 は無い。GitHub の issue には 24 が使えるという書き込みがあるが、公式ドキュメントでは確認できない。
- Lambda の日付は「予測」で、変わることがあると書かれている。

出典: [endoflife.date](https://endoflife.date/)、[Lambda runtimes](https://docs.aws.amazon.com/lambda/latest/dg/lambda-runtimes.html)、[SWA languages and runtimes](https://learn.microsoft.com/en-us/azure/static-web-apps/languages-runtimes)、[Azure Functions supported languages](https://learn.microsoft.com/en-us/azure/azure-functions/supported-languages)、[Functions language support policy](https://learn.microsoft.com/en-us/azure/azure-functions/language-support-policy)、[Cloud Run runtime support](https://docs.cloud.google.com/run/docs/runtime-support)、[SWA issue 1724](https://github.com/Azure/static-web-apps/issues/1724)

## 更新の仕組み

### Renovate

| 観点                     | 分かったこと                                                                                                                                                                          | 根拠                |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------- |
| サブモジュールの中       | `cloneSubmodules` で取得はできる。ただし、更新対象のファイルを探す `getFileList` は `git ls-tree -r` の通常ファイルだけを返すので、**サブモジュールの中のマニフェストは見つからない** | 実装                |
| アンブレラに入れた場合   | 扱えるのは、アンブレラが直接持つファイル（ロック 2 つ、ルートの `pyproject.toml`・`package.json`、`mise.toml`、ワークフロー、devcontainer）                                           | 上の結果からの推論  |
| ロックの一括更新         | `uv.lock` は `lockFileMaintenance` で `uv lock` を使い全体を更新する。範囲の上限が無いので、**Python ではメジャー更新も一度に入る**                                                   | 実装・Step 1 の試算 |
| サブモジュールごとの導入 | マニフェストは読めるが、ロックが無い。下限だけの指定では、範囲を変える理由がほとんど生じない。上げてもアンブレラのロックには反映されない                                              | 上の結果からの推論  |
| ポインタの更新           | `git-submodules` マネージャーがある（ベータ、既定は無効）。このリポジトリでは 2 段階コミットの代わりにならない                                                                        | ドキュメント        |
| 対応範囲                 | uv（ワークスペース込み）・pnpm・mise・Terraform・Docker・Actions。単体スクリプト（PEP 723）は、対象ファイルを自分で指定すれば依存だけを扱える                                         | ドキュメント        |
| 権限（ホスト版）         | コード・PR・issue・チェック・ワークフローの読み書き、Dependabot alerts と管理設定の読み取り                                                                                           | ドキュメント        |
| 量の抑え方               | 同時に開く PR は 10、1 時間に 2 が既定。グループ化・スケジュール・Dependency Dashboard がある                                                                                         | ドキュメント        |
| 更新後の追加コマンド     | `postUpgradeTasks` は管理者の許可が要る。自分で動かす場合の手段と考える                                                                                                               | ドキュメント        |

### Dependabot

| 観点                   | 分かったこと                                                                                                                                                                        | 根拠               |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------ |
| サブモジュールの中     | clone は `--recurse-submodules` 付きで、uv のワークスペースのメンバーをサブモジュールからも読む。ただし、サブモジュールの中のファイルは「補助ファイル」になり、更新の対象にならない | 実装               |
| アンブレラでの更新 PR  | `uv.lock` だけを変える PR なら作れる可能性がある。下限の変更が要る更新はできない。pnpm も含め、**実際に動くかは未確認**                                                             | 上の結果からの推論 |
| サブモジュールでの導入 | ロックが無いので、Renovate と同じ問題がある                                                                                                                                         | 推論               |
| 対応範囲               | uv 0.11、pnpm 7〜12、Docker、Actions、Terraform（**1.15 系まで**）、devcontainer。mise は一覧に無い                                                                                 | ドキュメント       |
| 量の抑え方             | グループ化と `open-pull-requests-limit`。セキュリティ更新の PR は別枠で上限 10（変えられない）                                                                                      | ドキュメント       |
| 待機期間               | 通常の更新は既定で 3 日。セキュリティ更新には掛からない                                                                                                                             | ドキュメント       |

### Dependabot alerts

- 見るのは既定ブランチ（`main`）の依存グラフ。作業ブランチの状態は見ない。
- `pnpm-lock.yaml` は対応表にある。アンブレラのロックに全メンバーの版が入っているので、npm はアンブレラだけで検知できる見込み。
- `uv.lock` は公式の情報が食い違う。2025-12-16 の changelog は「uv のアラートに対応」とするが、依存グラフの対応表に uv は無い。実例では、`uv.lock` を使う `langchain-ai/langchain` の依存グラフに `uv.lock` が載り、SBOM に PyPI のパッケージが固定版で並んでいた。**対応していると見られるが、このリポジトリでは未確認**（依存グラフが 0 件のため）。
- サブモジュールの中にだけあるロック（`admin-web`・`web-lookup`・`doc-transcription`・`textgraph`）、`requirements.txt`、Terraform は、そのサブモジュールでも有効にしないと検知できない。
- ロックで版が決まらないもの（公開中の `dynamic_prompt`、入れた後の CLI）は対象外。
- SHA で固定した Action には、アラートが出ない。
- 有効にするのはリポジトリの設定だけで、ファイルも外部アプリも要らない。

### 自前の月次レポート

- `model-refresh.yml` は、サブモジュール込みの checkout、`contents: read` と `issues: write` だけの権限、レポートをジョブの要約に出し、必要なときだけ issue を開く（開いていれば更新する）形。**この形はそのまま使える。** `model_refresh_report.py` の中身はモデル専用なので、集める処理は新しく書く。
- 入力の候補: endoflife.date の API、`pnpm audit`・`pnpm outdated -r`、`uv audit --frozen`、`uv lock --upgrade --dry-run`。どれも認証が要らず、手元で動いた。`uv audit` は uv だけで完結するが、0.11.32 では実験的な機能で、変わることがある。件数は 77 件で、Step 1 の `pip-audit` の 46 件（ID の重複を除く）と合わない。差の理由は調べていないので、使う前に確かめる。
- サブモジュール・複数のロック・クラウドの実行環境を 1 か所で扱えるのは、比べた中ではこれだけ。
- 欠点は、集める処理を自分で保守することと、月 1 回なので脆弱性に気づくのが遅れること。後者は Dependabot alerts で補える。

### エージェントによる更新

- 手元のエージェントなら、今の手順（サブモジュールでコミット → ポインタ更新 → サブモジュールが先の PR）をそのまま使える。必要な文書とレシピは揃っている。
- GitHub Actions の上で動かす場合、既定の `GITHUB_TOKEN` はそのリポジトリにしか書けない。サブモジュールに書くには、複数リポジトリへの書き込み権限を持つトークンか App を置くことになる。
- 検証は CI で動くテストに限られる（Step 1 の「気づけないもの」）。

### ブランチ運用との関係

- Renovate・Dependabot の PR は、自分のブランチから `main` に直接出る。`main` へは PR 経由という決まりには反しない。
- マージするたびに、各端末の作業ブランチへ `main` を取り込む必要がある。`uv.lock` は作業ブランチのコミット時のフックも書き換えるので、競合しやすい。
- 「サブモジュールの PR が先、アンブレラが後」の順番は、どちらのツールも作れない。

出典: [Renovate configuration options](https://docs.renovatebot.com/configuration-options/)、[git-submodules](https://docs.renovatebot.com/modules/manager/git-submodules/)、[pep621](https://docs.renovatebot.com/modules/manager/pep621/)、[pep723](https://docs.renovatebot.com/modules/manager/pep723/)、[Renovate の権限](https://docs.renovatebot.com/security-and-permissions/)、[Renovate の実装](https://github.com/renovatebot/renovate/blob/main/lib/util/git/index.ts)、[Dependabot supported ecosystems](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories)、[Dependabot options](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)、[Dependabot alerts](https://docs.github.com/en/code-security/concepts/supply-chain-security/dependabot-alerts)、[依存グラフの対応表](https://docs.github.com/en/code-security/reference/supply-chain-security/dependency-graph-supported-package-ecosystems)、[uv のアラート対応](https://github.blog/changelog/2025-12-16-dependabot-security-updates-now-support-uv)、Dependabot の実装（[file_fetchers/base.rb](https://github.com/dependabot/dependabot-core/blob/main/common/lib/dependabot/file_fetchers/base.rb)、[uv の workspace_fetcher.rb](https://github.com/dependabot/dependabot-core/blob/main/uv/lib/dependabot/uv/file_fetcher/workspace_fetcher.rb)）

## 安全に上げるための設定

### 待機期間

| ツール  | 既定                                                                           | 設定する場所                                                                         | 急ぐときの外し方                                                           |
| ------- | ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| pnpm 11 | **1 日（1440 分）が既に有効。** ただし、条件に合う版が無ければ新しい版を入れる | `pnpm-workspace.yaml` の `minimumReleaseAge`。明示すると、合う版が無いときは失敗する | `minimumReleaseAgeExclude`。`pnpm audit --fix` は、必要なら自動で書き足す  |
| uv      | 無し                                                                           | `[tool.uv] exclude-newer = "7 days"` のような期間指定                                | `exclude-newer-package` でパッケージごとに日付を指定するか、`false` で外す |

- uv 0.11.32 で `uv lock --upgrade --dry-run --exclude-newer "7 days"` を試した。
  - そのままでは**失敗した**。`agentflow` の `claude-agent-sdk>=0.2.201` が、前日に公開された版を下限にしているため。
  - `claude-agent-sdk` だけを外すと成功し、更新は 92 件から 90 件になった。メジャー更新はそのまま入る。**待機期間は、メジャー更新を防ぐ手段にはならない。**
- `uv tool` のコマンドは、プロジェクトの設定を読まず、ユーザー単位の設定だけを読む。CLI を入れるときの待機期間は、端末ごとの設定か `--exclude-newer` で付ける。

### メジャー更新を混ぜない方法

Python の依存は下限だけなので、`uv lock --upgrade` では防げない。方法は 2 つ。

1. 依存に上限を書く（`fastmcp>=3.4,<4`）。ロックを使わない成果物にも効く。上げるときは、サブモジュールのマニフェストを変える。
2. `uv lock --upgrade-package "<name><上限>"` で、対象を絞って上げる。マニフェストは変わらないが、ロックを使わない成果物には効かない。

npm は `^` の指定が多く、範囲の中の更新でメジャーが上がることは基本的に無い。

### ロックファイルを使わない成果物

| 成果物                       | 固定する方法                                                                                                                                                                                                                              |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `dynamic_prompt`（イメージ） | デプロイの前に `uv export --frozen --package dynamic-prompt --no-dev` で一覧を作り、イメージの中ではそれを入れる。出力を試し、`uv.lock` と同じ `fastmcp` 3.4.6・`mcp` 1.29.0 になった。**そのまま使うと、稼働中の 4.2.6 から 3 系へ戻る** |
| `uv tool install` の CLI     | 配る側でできるのは、依存に上限を書くことだけ。入れる側は `--constraints` で一覧を渡せるが、毎回指定してもらう必要がある                                                                                                                   |
| uv のイメージ                | `uv:latest` を版のタグに変える                                                                                                                                                                                                            |

### GitHub Actions の固定

- 2026-10-28 に、ワークフローのロックファイル（`.github/workflows/actions.lock`）が正式版になった。Free プランでも使える。タグやブランチの指定を残したまま、実行するコミットを間接依存まで固定する。
- GitHub の公式ガイドは、これを一番強い対策とし、採用できるなら SHA での固定より優先するとしている。
- `gh actions-lock`（gh の拡張）で作り、ワークフローごとに導入できる。Dependabot は、Action の更新と同じ PR でロックも作り直す。
- 再利用ワークフローの呼び出し（`jobs.<id>.uses`）は対象外。
- ブランチの指定も固定できるので、`pr-agent.yml` の `@main` にも使える。ただし、このリポジトリで試してはいない。gh-aw の生成物との共存も未確認。

出典: [pnpm 11 の設定](https://pnpm.io/11.x/settings/dependency-resolution)、[pnpm audit](https://pnpm.io/11.x/cli/audit)、[uv resolution](https://docs.astral.sh/uv/concepts/resolution/)、[uv configuration files](https://docs.astral.sh/uv/concepts/configuration-files/)、[ロックファイルの正式版](https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available)、[Workflow dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles)、[Secure use reference](https://docs.github.com/en/actions/reference/security/secure-use)

## 未確認のまま残したこと

設定の変更やアプリの導入が要るので、試すかどうかを Step 3 で聞く。

- Dependabot alerts をアンブレラで有効にしたとき、`uv.lock` と `pnpm-lock.yaml` の全メンバー分が出るか
- Dependabot の更新 PR が、サブモジュール構成で実際に作れるか
- Static Web Apps の API で、対応表に無い `node:24` が使えるか
- `actions.lock` を、gh-aw の生成物があるリポジトリで使えるか
