---
type: Repo Convention
title: tools/配下のディレクトリ構成規約
description: Explains the directory conventions this repo uses for convenience scripts under tools/ — one directory per tool, either directly under tools/ or inside one level of category folder (llm/, coding-agent/, web-research/, openrouter/), its own README/AGENTS.md/CLAUDE.md import chain, turning it into a globally installable CLI via a package manifest entrypoint, and the expectation that first-class tools expose version metadata and --version. Use when adding a new script/tool to tools/, deciding which category folder it belongs in or whether it needs a real package, or wiring up its CLAUDE.md.
tags: [tools, repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# tools/配下のディレクトリ構成規約

このリポジトリの`tools/`配下は、便利スクリプト・CLIごとに1ディレクトリを割り当てる方針で構成されている。新しいスクリプトを追加する際は、既存ツール（`tools/llm/aim`、`tools/web-research/tav-cli`、`tools/openrouter`等）と同じ形に揃える。

## 配置単位

- 1ツール1ディレクトリ。置き場所は`tools/<name>`か、1段のカテゴリフォルダの中の`tools/<category>/<name>`のどちらか。カテゴリは1段まで（`tools/<category>/<sub>/<name>`にはしない）
- 現行のカテゴリと振り分け基準:
  - `llm/` — AIモデル・エージェントを呼び出すツール（`aim`・`my-agents`・`imagegen`）
  - `coding-agent/` — AIコーディングエージェントの運用に関わるツール（`agents-rules`・`ai-usage`）
  - `web-research/` — Web・公式ドキュメント・公開コードを調べるツール（`awsdocs`・`grepapp`・`gdevdocs`・`mslearn`・`tav-cli`・`ctx7`）
  - `openrouter/` — OpenRouterのモデル一覧・選定の補助（`openrouter`。Node の CLI `openrouter-models`）。モデルを呼び出すのではないので`llm/`とは分ける
  - `browser/` — `playwright-cli`によるブラウザ操作を補助するツールと、その実測用のローカルテストサイト（`pwq`・`pwdo`・`test-sites`）。`test-sites`はCLIではないので`repo-tools.yaml`に載せない
- どのカテゴリにも当てはまらないCLIは`tools/<name>`に置く（`skill-tools`・`textgraph`・`pyinspect`・`npminspect`等）。同じ性質のツールが複数そろったら新しいカテゴリを作ってよい。そのときは本節に1行足す
- Pythonパッケージ化が不要なディレクトリもある。すべてを無理に`uv`ワークスペースへ載せる必要はない（判断基準は[uv-workspace](./uv-workspace.md)参照）
- AI の SDK/CLI を組み合わせて手元でカスタマイズして使うワークフロー（CLI ラッパー、サンドボックス、定期実行など）は`tools/`ではなく`workflow/`サブモジュールに置く。そのうち他のリポジトリから使うインストール型のCLI（`agentflow-workflows`・`automation`・`claude-docker`・`issue-to-pr`・`site-review`）は、`workflow/`に置いたまま`repo-tools.yaml`に登録する（[repo-layout](./repo-layout.md#置き場所の判定基準)）
- ツールではないインフラ定義（IaC・Docker 構成・運用スクリプト）は`tools/`ではなく`infra/`サブモジュールに置く（[repo-layout](./repo-layout.md#置き場所の判定基準)）

## 役割索引

人間向けの役割索引は [tools/README.md](../../tools/README.md)。使い方は各ディレクトリの README に書く。

`repo-tools.yaml` の `path` と公開インストールパス（`uv tool install --editable tools/<category>/<name>` など）は、ツールの実際の置き場所に合わせる。ディレクトリを動かすと利用者のインストールパスが変わる（破壊的変更）。動かしたら `repo-tools.yaml`・ルートの `pyproject.toml`／`pnpm-workspace.yaml` を同時に直し、[docs/integrations/cli-tools.md](../../docs/integrations/cli-tools.md) に入れ直しの注記を残す。`repo-tools.yaml` のキー・パッケージ名・コマンド名は、動かしても変えない。

## 各ツールディレクトリの最低限の構成

- `README.md` — 人間向け。何をするツールか、セットアップ（APIキー等）、使い方、ファイル構成
- `AGENTS.md` — 中身は`@./README.md`の1行のみ。例外として、壊してはいけない実装規約を持つツールは`@./README.md`の後に規約本文を書いてよい（`tools/llm/my-agents`・`tools/browser/pwq`・`tools/browser/pwdo`・`tools/browser/test-sites`）
- `CLAUDE.md` — 中身は`@./AGENTS.md`の1行のみ

この`CLAUDE.md → AGENTS.md → README.md`という参照チェーンは、リポジトリルート自体の`CLAUDE.md → AGENTS.md → README.md`と同じ形。同じ説明文を複数箇所に重複させず、人間が読むREADME.mdをそのままAIツールへの指示としても使い回す。新しいツールを追加したら、このチェーンを必ず用意する。

## 実装スタイルの選び方

- **単一モジュール**: 小さく状態を持たないCLIなら1ファイル+`[tool.setuptools] py-modules = [...]`で十分
- **パッケージ+tests/**: 内部構造やユニットテストを持つ規模になったら、パッケージディレクトリ＋`tests/`に分ける（`tools/web-research/tav-cli/tav_core/`、Nodeなら`tools/openrouter/src/` + `tools/openrouter/tests/`）
- **ロジックをサイトと共有するNodeパッケージ**: CLIと同じロジックをサイトなどからも使うなら、パッケージを分けずに`package.json`の`exports`にサブパスを足して`workspace:*`で参照させる（`tools/openrouter`の`exports["./core"]`を`site/openrouter-site`が使う）。共有するコードにはNode専用API（`node:*`）を入れない

最初から過剰にパッケージ化せず、複雑さが増えたタイミングで単一モジュールからパッケージへ切り出す。

## グローバルCLI化

ツール自身のマニフェストでエントリポイントを定義する（Pythonなら`pyproject.toml`の`[project.scripts]`、Nodeなら`package.json`の`bin`。例: `ctx7 = "ctx7_cli:main"`、`tav = "tav_cli:main"`）。インストールコマンド（`uv tool install --editable tools/<name>`や`pnpm add -g .`）はツールのREADME.mdに明記し、複数ツールをまとめてインストールしたい場合は`docs/integrations/justfile`にレシピを足す（[justfile-conventions](./justfile-conventions.md)参照）。first-class CLIにしたら、そのマニフェストに`version`を持たせ、公開エントリポイントは`--version`で`<command> <version>`を返すようにする。詳細は[tool-conventions](./tool-conventions.md)を参照。

## 使い方スキルを併設するかの判断

ツールを作った時点で、CLIとしての使い方に迷いが生じそうなら（フラグの意味、enum値の選び方、ログの意味論など）、対応する使い方スキルを検討する。使い方FBは各ツールの独自フラグではなく`skill-tools feedback add`が受ける。判断基準・置き場所は[tool-companion-skills](./tool-companion-skills.md)を参照。

## 関連

- [uv-workspace](./uv-workspace.md) — Pythonパッケージとしてのワークスペース管理（`uv sync`/`uv tool install`の使い分け）
- [tool-companion-skills](./tool-companion-skills.md) — ツールに使い方スキルを併設する方針と置き場所。FBは `skill-tools feedback add`
- [skill-tool-relations](./skill-tool-relations.md) — グループフォルダはツール→ツールの辺の代わりにしない。依存は `repo-tools.yaml` の `requires_tools` に書く
- [justfile-conventions](./justfile-conventions.md) — インストール・実行コマンドをjustfileレシピとして揃える規約
- [tool-conventions](./tool-conventions.md) — 版数SSOT、`--version`、設定の読み込み（レイヤー設定 / 固定パス`.env`）の規約

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。詳細は[ai-tools-config](./ai-tools-config.md)参照。
