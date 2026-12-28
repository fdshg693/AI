---
type: Setup Guide
title: このリポジトリのCLIツールのインストール方法
description: Explains how to install this repository's own CLI tools (aim, tav-cli, skill-tools, textgraph, agents-rules, azspeech, imagegen, agentflow-workflows, agent-mailbox, site-review, automation, claude-docker, issue-to-pr) via docs/integrations/justfile's *-local (editable, for a cloned checkout) and *-git (uv tool install from a git URL, no clone needed) recipe pairs (aim, agentflow-workflows, site-review, automation, claude-docker and issue-to-pr are local-only; aim is built and installed with pnpm), plus how release:true packages are pinned with a git tag. Use when a skill or script fails because a prerequisite CLI isn't installed, or when deciding whether to install editable-local vs git-remote vs a pinned tag.
tags: [tools]
generated: { by: reference_agent/claude-sonnet-5, at: 2026-08-09T15:58:38Z }
status: stable
---

# CLI ツールインストール

幾つかのスキルやスクリプトで前提となっている、CLIツールのインストール方法を記載する。インストールコマンドの正本は同階層の `justfile` で、リポジトリルートからは `just -f docs/integrations/justfile <recipe>` で実行する。

`skill-tools` の本体は [tools/skill-tools/](../../tools/skill-tools/) にある。ここには導入レシピだけを書き、コマンドの詳細はそちらの README に任せる。

インストールコマンドは `docs\integrations\justfile` を参照。次の2通りのインストール方法を用意している（`aim`・`agentflow-workflows`・`site-review`・`automation`・`claude-docker`・`issue-to-pr` は local だけ）。

- **local**（`*-local` レシピ）: リポジトリを clone 済みの開発者向け。エディタブルインストール（`uv tool install --editable`、`pip install -e` の代替）なので、ソースを編集すれば即座に反映される。`aim` だけは Node 製で、ビルドして pnpm で入れる。
- **git**（`*-git` レシピ）: リポジトリを clone せずに手軽に入れたい場合向け。`uv tool install "git+<repo_url>#subdirectory=..."` でGitHub上のソースを直接インストールする。エディタブルではないため、更新を取り込むには同じコマンドを再実行する。`docs\integrations\justfile` 内の `repo_url` を実際のリポジトリURLに置き換えてから使うこと。

入れた後に要る API キーなどの設定は [device-setup](device-setup.md) にまとめてある。

## 1. aim CLI

- `tools\llm\aim\README.md` を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile aim-local`（clone済み）。依存の導入・ビルド・pnpm でのグローバルインストールをまとめて行う。ソースを更新したら同じコマンドを再実行する。
- `-git` レシピは無い。ビルドが要るため。

## 2. tav-cli

- `tools\web-research\tav-cli\README.md` を参照。Tavily SDK を利用する検索・抽出・サイトマップ・クロール・Research 用の `tav` CLI ラッパーです。
- インストール: リポジトリルートから `just -f docs/integrations/justfile tavily-local`（clone済み）または `just -f docs/integrations/justfile tavily-git`（clone不要）
- 実行前に `tools\web-research\tav-cli\.env` へ `TAVILY_API_KEY` を設定するか、環境変数に設定してください。

インストール後は、例えば次のように実行します。

```bash
tav search "Microsoft Fabric overview" --topic msfabric_overview
```

## 3. skill-tools

`skill-tools` は、`ai-tools.yaml` に登録された plugin / workspace root の `SKILL.md` bundle の一覧・配置と、スキル・エージェントフック・CLI ツールの横断検索をまとめて扱う CLI です。`maintenance/plugin/` のような未登録領域は対象外です。

- 詳細なコマンド・設定形式・安全性は [tools/skill-tools/docs/](../../tools/skill-tools/docs/)（入口は [README](../../tools/skill-tools/README.md)）を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile skill-tools-local`（clone済み）または `just -f docs/integrations/justfile skill-tools-git`（clone不要）。
- インストールレシピは `skill-tools config init` も実行し、グローバル設定ファイルを作成する。対象プロジェクトの `skill-tools.yaml`（既定は CWD、`--project-dir <path>` を付けたときはそのディレクトリのもの）はグローバル設定への差分として source / index / destination を上書きできる。
- `skill-tools skills list` で source path（local なら絶対パス、GitHub なら blob URL）を確認して、`skill-tools skills install <source path または一意な名前>` で導入する。`skill-tools skills install self` は skill-tools 自身のコンパニオンスキル（`self_skill` 設定、既定は `skill-tools-cli`）を入れる。
- 既定ではプロジェクトの `.claude/skills/<skill-name>/` に展開する。`skill-tools.yaml` にリポジトリ相対 canonical ID ごとの `destination` を指定すれば `.agents/skills/` や `Docs/` などへ変更できる。
- 全プロジェクト共通で使うスキルは `skill-tools skills install --global <skill>` でユーザー全体の場所（既定は `~/.claude/skills/`、target ごとに `global_destination` で変更）へ入れる。`--global` ではプロジェクトの `skill-tools.yaml` を読まず、`skills installed` / `skills update` / `skills remove` にも `--global` を付けて管理する。ホームをプロジェクトにした `skills install` / `skills update` は止まるので、ユーザー全体へは `--global` を使う。
- ローカル source の `skills install` はスキル同梱の生成物（`.venv`、`__pycache__`、`node_modules` 等）を同梱しない。除外/包含は source の `tools/skill-tools/.gitignore` と `tools/skill-tools/.skill-tools` の `include:` で決まり、`.env` は既定除外（コピーさせたい場合だけ利用者が追記する）。優先順位は [tools/skill-tools/docs/bundle-policy.md](../../tools/skill-tools/docs/bundle-policy.md) を参照。
- `skill-tools index build` は CLI 専用のグローバルキャッシュを作成し、`skill-tools index search --query "<検索語>"` は CWD に依存せずその snapshot を検索する。対象はスキル・配布するフック・`repo-tools.yaml` のツール・テンプレートで、`--kind skill|hook|tool|template` で絞れる（`template` は 0.24.0 以降）。GitHub source は build 時に解決済み commit SHA へ固定する。
- `skill-tools templates install <名前>` で、テンプレート（`templates/core/` のプラン運用など）を CWD のプロジェクトに導入する。更新は `templates update`、記録はコミットする `skill-tools.templates.lock`（0.25.0 以降。[tools/skill-tools/docs/templates.md](../../tools/skill-tools/docs/templates.md)）。
- インデックスは既定で7日間キャッシュされ、その間の `index build` は再生成せずスキップする。強制的に作り直すなら `skill-tools index build --force`（日数を変えるなら `--max-age-days N`、`0` は常に再生成）。再生成時も `name` / `description` が変わっていない項目は前回のベクトルを再利用し、`embedded: N, reused: M` として件数が出る。
- `index search` は fingerprint 不一致やインデックスの古さでは失敗せず、stderr の警告にとどめる。別 source のインデックス・未作成は非ゼロ終了。
- `OPENROUTER_API_KEY` は任意（0.33.0 以降）。無いとき、または `index search` で API につながらないときは、語彙検索だけで結果を返し、stderr に 1 行で知らせる。後からキーを設定して `index build` を実行すると、足りない埋め込みを足す。
- APIキーはプロセス環境変数を優先し、ソース checkout から実行する場合は `tools/skill-tools/.env` に `OPENROUTER_API_KEY` を置けます。`site/skills-site/.env` は参照しません。
- 新規に追加した skill が AI ツールに表示されない場合は、セッションまたは IDE を再起動する。

## 4. textgraph

文書にあるローカルファイルへのリンクを調べ、リンク切れ・移動で切れたリンクの修正・変更したファイルを指す文書の一覧を出す CLI。API キーも準備も不要で、git リポジトリの中で `textgraph check` を実行すれば動く。まだコミットしていない変更で生じた切れだけを見るなら `textgraph check --changed`。文書に書いた http(s) の URL が切れていないかは `textgraph urls` で調べる（ネットワークを使う）。

- 詳細は [tools/textgraph/README.md](../../tools/textgraph/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile textgraph-local`（clone済み）または `just -f docs/integrations/justfile textgraph-git`（clone不要）。

## 5. agents-rules

- [tools/coding-agent/agents-rules/README.md](../../tools/coding-agent/agents-rules/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile agents-rules-local`（clone済み）または `just -f docs/integrations/justfile agents-rules-git`（clone不要）。

## 6. azspeech

Azure AI Speech でテキスト・SSML・対話台本を音声ファイル（mp3 / wav）にする CLI。

- 詳細は [tools/azspeech/README.md](../../tools/azspeech/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile azspeech-local`（clone済み）または `just -f docs/integrations/justfile azspeech-git`（clone不要）。
- 実行前に Azure の Speech リソースのキーとリージョンを、環境変数 `AZURE_SPEECH_KEY`・`AZURE_SPEECH_REGION` かグローバル設定 `~/.config/azspeech/config.toml` に設定する。リソースの作り方とキーの書き込みは [infra/azure-speech/README.md](../../infra/azure-speech/README.md)。

## 7. imagegen

OpenAI（Image API）・Gemini で、HTML のスライドや資料の挿絵を指定のパスに書き出す CLI。画像ごとに縮小版・サイドカー JSON・Claude が読むときの推定トークンも出す。

- 詳細は [tools/llm/imagegen/README.md](../../tools/llm/imagegen/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile imagegen-local`（clone済み）または `just -f docs/integrations/justfile imagegen-git`（clone不要）。
- 実行前に使うプロバイダのキー（`OPENAI_API_KEY` か `GEMINI_API_KEY`、片方だけでよい）を、環境変数かグローバル設定 `~/.config/imagegen/config.toml` に設定する。`imagegen inspect` はキー無しで動く。

## 8. agentflow-workflows

Claude・Codex・Cursor・Copilot・Cline・Antigravity を別セッションで動かすワークフロー CLI。単発実行と、TODO を使った反復実行ができる。

- 設定・API キー・コアごとの準備は [workflow/agentflow-workflows/AGENTS.md](../../workflow/agentflow-workflows/AGENTS.md#他のリポジトリで使う) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile agentflow-workflows-local`（clone済み）。`skill-tools tools install agentflow-workflows` でも同じものが入る。
- 入るのは claude コアだけ。ほかのコアも使うなら、使う extra をすべて並べて入れ直す。

  ```bash
  uv tool install --reinstall --editable "workflow/agentflow-workflows[claude,codex]"
  ```

  そのあとで `agentflow-workflows-local` か `tools install agentflow-workflows` を実行すると、extra は `[claude]` だけに戻る。

- 前の名前の `agentflow` が入っている端末では、先に `uv tool uninstall agentflow` をする（コマンド名が変わった。設定の場所は同じ）。
- `-git` レシピは無い。非 editable では Cline コアの bridge と設定の見本ファイルが入らず、`--version` も動かないため。

## 9. agent-mailbox

別の端末・worktree・リポジトリで動く AI のセッションと、作業依頼と返信をやり取りする CLI。

- 詳細は [tools/agent-mailbox/README.md](../../tools/agent-mailbox/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile agent-mailbox-local`（clone済み）または `just -f docs/integrations/justfile agent-mailbox-git`（clone不要）。
- 実行前に、サーバー（[infra/agent-mailbox](../../infra/agent-mailbox/README.md)）に端末を登録し、自分の端末で `agent-mailbox init` を実行する。
- CLI が古いと表示されたら、[更新](../../tools/agent-mailbox/README.md#更新)の手順で上げる。

## 10. site-review

サイトを巡回して画面つきの地図を作り（課金なし）、移動の分かりやすさとデザインを AI で評価する（課金あり）CLI。

- 詳細は [workflow/site-review/README.md](../../workflow/site-review/README.md#別のリポジトリで使う) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile site-review-local`（clone済み）。`skill-tools tools install site-review` でも同じものが入る。
- `playwright-cli` が別に要る（`pnpm add -g @playwright/cli`）。評価（`run`）を使うなら、入れたあとに `site-review init` で設定を作る。
- `-git` レシピは無い。同じ workspace の `agentflow` に依存し、AI への指示と設定の見本も clone の中のものを読むため。

## 11. automation

コマンドを決まった時刻や間隔で動かし、結果の履歴を残す CLI。Windows タスクスケジューラ・macOS LaunchAgent・Linux の systemd --user に登録する。GitHub の ISSUE をきっかけに起動することもできる。

- 詳細は [workflow/automation/README.md](../../workflow/automation/README.md#別のリポジトリで使う) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile automation-local`（clone済み）。`skill-tools tools install automation` でも同じものが入る。
- 入れたあとに `automation init` で設定を作る。同期（`timer sync`）に使う YAML は、端末に 1 つだけにする。
- `-git` レシピは無い。`automation init` が写す見本を clone の中に置いているため。

## 12. claude-docker と issue-to-pr

`issue-to-pr` は、GitHub の ISSUE 1 件を使い捨ての Docker コンテナの Claude に実装させ、PR にする CLI（課金あり）。`claude-docker` は、そのコンテナを動かす CLI で、単体でも使える。

- 詳細は [workflow/issue-to-pr/README.md](../../workflow/issue-to-pr/README.md#別のリポジトリで使う) と [workflow/claude-docker/README.md](../../workflow/claude-docker/README.md) を参照。
- インストール: リポジトリルートから `just -f docs/integrations/justfile claude-docker-local` と `just -f docs/integrations/justfile issue-to-pr-local`（clone済み）。`skill-tools tools install <名前>` でも同じものが入る。`issue-to-pr` を使うには両方が要る。
- 入れたあとに `claude-docker build` でイメージを、`issue-to-pr init` で設定を作る。Docker と、ログイン済みの `gh`、`ANTHROPIC_API_KEY` も要る。
- `-git` レシピは無い。`Dockerfile` と設定の見本を clone から読むため。

## 13. Cline プラグイン

`cline-personal-info` は Cline 向けプラグインの導入で、CLI の `uv tool install` とは別手順。詳細と Windows での既知の不具合は [cline](cline.md) を参照。リポジトリルートから `just -f docs/integrations/justfile cline-personal-info`。

## タグ+Releaseによるバージョン管理

対象パッケージについて、`tools/` サブモジュール（[fdshg693/AI-tools](https://github.com/fdshg693/AI-tools)）の `.github/workflows/tool-release.yml` が、AI-tools の main ブランチへの push をトリガーに、パッケージごとの git タグと GitHub Release を自動発行する。スケジュール実行ではなく「`pyproject.toml`（Node なら `package.json`）のバージョンが上がった」ときだけ発行される（対象タグが既に存在する場合はサイレントにスキップ）。

- タグ命名規則: `<pyproject（Node なら package.json）のnameフィールド>-v<version>`（例: `tav-cli-v3.2.16`）
- 対象パッケージの正本はアンブレラの `registry/repo-tools.yaml` の `release: true` なエントリ（`tool-release.yml` の `discover` ジョブがアンブレラの main から動的に読む。詳細は [repo-tools-config](../../maintenance/docs/repo-tools-config.md) 参照）。以下の表は現状把握用の参考情報（11。ワークスペース内の兄弟パッケージに依存しないもののみ）

  | パッケージ名        | ディレクトリ                  |
  | ------------------- | ----------------------------- |
  | `azspeech`          | `tools/azspeech`              |
  | `agent-mailbox`     | `tools/agent-mailbox`         |
  | `imagegen`          | `tools/llm/imagegen`          |
  | `grepapp-cli`       | `tools/web-research/grepapp`  |
  | `tav-cli`           | `tools/web-research/tav-cli`  |
  | `mslearn-cli`       | `tools/web-research/mslearn`  |
  | `awsdocs-cli`       | `tools/web-research/awsdocs`  |
  | `gdevdocs-cli`      | `tools/web-research/gdevdocs` |
  | `ctx7-cli`          | `tools/web-research/ctx7`     |
  | `textgraph`         | `tools/textgraph`             |
  | `openrouter-models` | `tools/openrouter`            |

- `my-agents` は対象外。`[tool.uv.sources]` で workspace 内の兄弟パッケージ（`mslearn-cli`・`tav-cli`）を参照しているが、この解決は `uv build` が生成する wheel には反映されず、workspace 外で単体インストールすると壊れるため（依存パッケージ名が PyPI 上に存在せずインストールエラーになる）。なお依存名が PyPI 上の無関係なパッケージと一致すると、エラーなくインストールされて実行時に `ModuleNotFoundError` で壊れる（dependency confusion。例: `textgraph` は [pytextgraph](https://github.com/markeganfuller/pytextgraph) という別パッケージに誤解決される）。このため `justfile` にも `my-agents` 向けの `-git` レシピは意図的に追加していない。

- ピン留めインストール（Python の対象10パッケージ）:

  ```bash
  uv tool install "git+https://github.com/fdshg693/AI-tools.git@<tag>#subdirectory=<dir>"
  # 例
  uv tool install "git+https://github.com/fdshg693/AI-tools.git@tav-cli-v3.2.16#subdirectory=web-research/tav-cli"
  ```

  `<dir>` は上表の「ディレクトリ」列から先頭の `tools/` を除いたもの（AI-tools ではリポジトリ直下にある）。ただし `subdirectory=` はそのタグの時点の置き場所に合わせる（2026-11 の再編より前のタグは、カテゴリフォルダの無い旧パス。例: `tav-cli-v3.2.10` は `tav-cli`）。`justfile` の `*-git` レシピ（常に最新mainを追う）と異なり、`@<tag>` を固定することで特定バージョンにピン留めできる。

- Node の `openrouter-models` は Release に `pnpm pack` の tarball を添付する。`pnpm add -g https://github.com/fdshg693/AI-tools/releases/download/openrouter-models-v<version>/openrouter-models-<version>.tgz` で入れる。

## 関連

- [claude-code](claude-code.md) — `my-tools`・`workflow-tools` プラグインなど、ここでインストールしたCLIを前提にするAIツール側の導入手順
