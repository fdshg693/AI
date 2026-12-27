---
type: Design Decision
title: GitHub Actions駆動のリリース・デプロイ・自動化ライフサイクル
description: Explains how this repository's release/deploy and issue/PR automation entirely run on GitHub Actions under .github/workflows/ — the skills-site build-verify-deploy-tag pipeline to Azure Static Web Apps, the gh-aw agentic workflows (Markdown source compiled to *.lock.yml, plus the auto-generated maintenance workflow), and the Claude/Codex/PR-Agent issue and PR bots. Use when a GitHub Actions run fails, when asked how a deploy/release actually happens in this repo, when adding or editing anything under .github/workflows/, or when deciding which secret a given workflow needs.
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# GitHub Actions駆動のリリース・デプロイ・自動化ライフサイクル

このリポジトリには専用のリリースツールやデプロイCLIは無く、`.github/workflows/`配下のGitHub Actionsだけでリリース・デプロイと、issue/PRの自動応答が完結する。ブランチ運用はmain 1本＋PRマージ（`git log`で確認できる`Merge pull request`コミットが実態）で、専用のリリースブランチやタグ運用も自動化側（後述のdeployタグ）に任せている。

このリポジトリは[MIT License](../../LICENSE)で、誰でも自由にFork・改変・再配布してよい。一方でここで説明するGitHub Actions駆動の自動化（issue/PR bot、skills-siteのデプロイ）は第三者には開放していない設定になっている（後述の`author_association`ガードとFork PRでのシークレット非公開）。コントリビュート方法とこの制限の位置づけは[CONTRIBUTING.md](../../CONTRIBUTING.md)を参照。

サブモジュール（skills / tools / agent-compat / site / workflow / infra / templates / mcps / experiments / chat-skills）はアンブレラのワークフローから`actions/checkout`の`submodules: recursive`で取得する。`paths:`フィルタはサブモジュールの中のパターンでは発火しないので、サブモジュールのパス（gitlink）を書く。生成物の再生成漏れと`uv lock --check`は`umbrella-check.yml`が検査する。CLIのタグ+GitHub Releaseはアンブレラではなく`tools/`サブモジュール（fdshg693/AI-tools）の`tool-release.yml`が作る（[repo-layout](./repo-layout.md#ci-とリリース)）。

大きく2系統に分かれる（ほかに定期レポートの`model-refresh.yml`・`dependency-refresh.yml`・`ci-time-report.yml`・`skill-tools-live.yml`がある。後述の3）。

1. **skills-siteのビルド→検証→デプロイ→タグ付け**（このリポジトリで唯一の「リリース・デプロイ」パイプライン）
2. **gh-aw / Claude / Codex / PR-Agentによるissue・PR自動化**（リリースではないが、GitHub上のライフサイクルを回す仕組みという点で同じ層）

## 1. skills-siteのリリース・デプロイパイプライン（`skill-site.yml`）

トリガーはサブモジュールのポインタ更新（`site`・`skills`・`tools`）、このワークフロー自身、`registry/ai-tools.yaml`等への push（main）/ pull_request / `workflow_dispatch`。サブモジュール側への push だけでは動かない。

- **`check-secrets`**: `push`かつ`main`、または`workflow_dispatch`のときだけ、`AZURE_STATIC_WEB_APPS_API_TOKEN`の存在を確認して無ければ即失敗させる（デプロイ専用シークレットなのでPRでは走らない）。
- **`verify`**: push/PR/workflow_dispatchすべてで実行。`OPENROUTER_API_KEY`（catalog buildのskill embeddings計算に必須）を明示チェックしてから`build`→`validate`→`test`を実行し、`dist`と`api`をartifactとしてアップロードする。forkからのPRはリポジトリのシークレットを読めないため、この`OPENROUTER_API_KEY`チェックで**意図的に**落ちる（バグではなく、埋め込み抜きの不完全なビルドをそのまま通過させない安全装置）。
- **`deploy`**: `push`かつ`main`、または`workflow_dispatch`のときだけ、`verify`のartifactをAzure Static Web Appsへアップロードし、成功後に`deploy-<UTC日時>-<short SHA>`形式のgit tagを作成してpushする。

ロールバック専用の操作は無い。過去の`deploy-*`タグから戻したいcommitを特定し、そのcommitへの再push、または該当commitをmainへcherry-pick/revertして通常のpushフローに乗せる。

このパイプラインの詳細（各シークレットの正確な用途、`OPENROUTER_API_KEY`がビルド時のGitHub SecretsとランタイムのAzure SWA Application settingで**別々に**必要な理由、障害時の切り分け手順）は[site/skills-site/AGENTS.md](../../site/skills-site/AGENTS.md)が正。ここでは全体像だけを扱い、重複させない。

## 2. issue/PR自動化（Claude / Codex / PR-Agent / gh-aw）

| ワークフロー                                      | トリガー                                     | 実行主体                                                                   | 必要なシークレット  |
| ------------------------------------------------- | -------------------------------------------- | -------------------------------------------------------------------------- | ------------------- |
| `claude-issue-triage.yml`                         | `issues: opened`                             | `anthropics/claude-code-action`（`/github-action:issue-triage`プロンプト） | `ANTHROPIC_API_KEY` |
| `codex-issue-triage.yml`                          | issue本文またはissueコメントに`@codex`       | `openai/codex-action`                                                      | `OPENAI_API_KEY`    |
| `pr-agent.yml`                                    | PRへのコメント（`/describe`, `/review`等）   | `the-pr-agent/pr-agent`                                                    | `OPENAI_KEY`        |
| `gaw-issue-triage.md`→`gaw-issue-triage.lock.yml` | issue本文/コメントで`/gaw`スラッシュコマンド | gh-aw（codexエンジン）                                                     | `OPENAI_API_KEY`    |
| `agentics-maintenance.yml`                        | 日次cron + `workflow_dispatch`               | gh-aw自動生成の保守ワークフロー                                            | `GITHUB_TOKEN`のみ  |

### gh-awの`.md`→`.lock.yml`という生成関係

`.github/workflows/gaw-issue-triage.md`のfrontmatter（`on.slash_command`, `safe-outputs`等）が実体で、`gaw-issue-triage.lock.yml`は[gh-aw](https://github.github.com/gh-aw/)がコンパイルした**生成物**（[repo-ssot-pattern](./repo-ssot-pattern.md)と同じ「SSOT→生成」の形）。`.lock.yml`を直接編集しても次のコンパイルで上書きされるため、`.md`側を直してから再コンパイルする。

```bash
just --justfile .github/workflows/justfile compile-one gaw-issue-triage
just --justfile .github/workflows/justfile compile        # 全ワークフロー
```

`agentics-maintenance.yml`も同じくgh-awが自動生成したファイル（ヘッダに`DO NOT EDIT`と明記）で、期限切れのsafe outputs掃除や`activity_report`/`forecast`等の手動保守操作を提供する。設定を変えたい場合はこのファイルを直接編集せず、`.github/workflows/aw.json`側の設定を変更して`gh aw compile`で再生成する。

### gh-aw の版

コンパイルに使う版は`.github/workflows/justfile`の`gh_aw_version`に宣言する。端末には`just --justfile .github/workflows/justfile install`でこの版を入れる。版が違うと、`.md`を変えていないワークフローの`.lock.yml`まで書き換わる。上げるときは、宣言の変更・`install`・`compile`を 1 つのコミットにまとめる。

### pr-agent のイメージを上げる

`pr-agent.yml`は、書き込み権限と API キーを渡すので、コンテナイメージのダイジェストで固定する。Action の SHA を固定しても、中で使うイメージは動くタグ（`pragent/pr-agent:github_action`）なので足りない。

1. [リリース](https://github.com/The-PR-Agent/pr-agent/releases)から、公開後 7 日以上たった版を選ぶ。
2. ダイジェストを調べる: `docker buildx imagetools inspect pragent/pr-agent:<版>-github_action`
3. 上流のビルドであることを確かめる: `gh attestation verify "oci://index.docker.io/pragent/pr-agent@sha256:<digest>" --repo The-PR-Agent/pr-agent`
4. `pr-agent.yml`の`uses`と、上のコメントの版を書き換える。

### 誰が起動できるか（author_associationによる制限）

このリポジトリはpublicなため、issueやPRコメントは書き込み権限の無い第三者でも作成できる。それだけで課金や書き込み権限込みのエージェントが起動しないよう、`claude-issue-triage.yml` / `codex-issue-triage.yml` / `pr-agent.yml`はいずれもジョブの`if`条件で`github.event.issue.author_association` / `github.event.comment.author_association`を`OWNER`または`COLLABORATOR`に制限している。`gaw-issue-triage.md`（gh-aw）は`pre_activation`ジョブの`is_team_member`チェックで同等の制限を自前実装済みのため、追加のガードは不要。

新しいissue/PR bot系ワークフローを追加するときは、同じ観点（誰が起動できるか、書き込み権限をどこまで渡すか）を必ず確認し、`author_association`によるガード無しでOWNER/COLLABORATOR以外に課金・書き込み権限を渡さない。

## 3. 定期レポート（`model-refresh.yml`・`dependency-refresh.yml`・`ci-time-report.yml`・`skill-tools-live.yml`）

いずれも cron（毎月 1 日。`skill-tools-live.yml`だけ毎週月曜）と`workflow_dispatch`で動き、対応が要るときだけ issue を立てる（open の issue があれば更新）。シークレットは使わず、書き込み権限は`issues: write`だけ。リポジトリは書き換えず PR も作らない。

`dependency-refresh.yml`は、言語・ツールの終了日（endoflife.date）、ロックファイルの脆弱性（`uv audit`・`pnpm audit`）、例外の見直し日、上げられる版を調べる。ラベルは`dependency-refresh`。情報源が取れなかったときも、そのことを書いて issue を立てる。詳細は[dependency-policy](./dependency-policy.md#月次の更新)。

`model-refresh.yml`は、モデル選定の SSOT（`registry/models.yaml`）を OpenRouter の現在の Pareto と比べ、再評価の要否を調べる。ラベルは`model-refresh`。詳細は[model-selection](./model-selection.md#定期更新)。

`ci-time-report.yml`は、CI の実行・ジョブ・メンバーごとの時間を GitHub API とジョブのログから集計し、上限超え、前の 30 日からの悪化、例外の見直し日を調べる。ラベルは`ci-time`。ログを読むため`actions: read`も持つ。時間を読めなかったときも、そのことを書いて issue を立てる。詳細は[ci-policy](./ci-policy.md#月次レポートの-issue-が立ったとき)。

`skill-tools-live.yml`は、GitHub から入れた skill-tools で、GitHub source のスキル・フック・テンプレートを実際に導入できるかを確かめる。ラベルは`skill-tools-live`。確認の中身は[`live_check.py`](../../tools/skill-tools/scripts/live_check.py)。手動実行では、CLI の ref（`cli_ref`。AI-tools）と source の ref（`source_ref`。このリポジトリ）を別々に指定できる。GitHub の障害やレート制限で無関係な PR が止まらないよう、PR の必須チェックにはしない。

### skill-tools-live の issue が立ったとき

issue の本文に、失敗したコマンドとエラーの末尾がある。全コマンドの結果は、リンク先の実行のサマリーにある。

| 失敗の内容                                        | 見る場所                                                                                                                               |
| ------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `uv tool install`か`--version`                    | AI-tools の`skill-tools/pyproject.toml`と、指定した ref があるか                                                                       |
| `an archive could not be used`                    | 書庫の取得（`skill_tools/source/github_archive.py`）。1 件ずつ読む方式に切り替わって動き続けるので、コマンドが成功していても失敗とする |
| `GitHub rate limit exhausted`・HTTP 5xx・時間切れ | GitHub 側の一時的な問題のことが多い。時間をおいて手動で動かし直す                                                                      |
| そのほか                                          | source 側の登録（`registry/`）か CLI の不具合。手元で`live_check.py`を同じ ref で動かして再現する                                      |

直したら手動実行で成功を確かめ、issue を閉じる（自動では閉じない）。

## 落とし穴

- **fork PRの`verify`失敗は意図した安全装置**。「CIが壊れている」と早合点して`OPENROUTER_API_KEY`チェックを削除・回避しない。
- **`*.lock.yml`を手編集しない**。gh-awの`.md`ソースを直して`gh aw compile --strict`（または上記justfileレシピ）で再生成する。
- **`OPENROUTER_API_KEY`は2箇所で別々に管理**される。GitHub Actions Secrets（`verify`のビルド時埋め込み計算用）と、Azure SWAのApplication setting（本番`/api/suggest`のランタイム用）は同じ名前でも別設定であり、片方を更新してももう片方には反映されない（詳細は[site/skills-site/AGENTS.md](../../site/skills-site/AGENTS.md)）。
- **`AZURE_STATIC_WEB_APPS_API_TOKEN`はデプロイトークン**であり、Application settingsの注入はできない。ランタイム用の環境変数を追加したい場合はAzure側で別途設定する。

## 関連

- [ci-policy](./ci-policy.md) — テストをいつ・どこで動かすか、時間の目標、遅くなったときの扱い
- [configuring-github](../plugin/skills/configuring-github/SKILL.md) — ワークフローが依存する GitHub 設定（Actions シークレット、workflow 権限、Pages の Source）
- [CONTRIBUTING.md](../../CONTRIBUTING.md) — MITライセンスでのFork可否と、GitHub Actions自動化を第三者に開放しない方針の説明
- [site/skills-site/AGENTS.md](../../site/skills-site/AGENTS.md) — skills-siteのビルド・検証・デプロイ・障害時対応の詳細（このドキュメントが要約する一次情報源）
- [repo-ssot-pattern](./repo-ssot-pattern.md) — 「1つのSSOT＋生成スクリプト」という設計思想（gh-awの`.md`→`.lock.yml`も同じ形）
- [ai-tools-config](./ai-tools-config.md) — このリポジトリの別のCI/自動化対象（マーケットプレイス・スキルカタログの生成とlefthook連携）
