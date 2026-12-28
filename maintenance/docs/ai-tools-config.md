---
type: Design Decision
title: リポジトリのAIツール設定・生成ファイル規約
description: Explains how this repository's AI-tool plugin/marketplace/skill-catalog files (marketplace.json, skill-catalog.json, CATALOG.md, Cline rules, Copilot instructions, README's tool section) are generated from ai-tools.yaml and regenerated. Use when adding/removing a Claude/Codex/Copilot/Cline plugin, when a generated file (marked "DO NOT EDIT MANUALLY") looks stale or wrong, or when asked how this repo's marketplace/catalog files are kept in sync.
tags: [repo-wide]
generated: { by: reference_agent/cline-glm-5.2, at: 2026-08-09T14:39:30Z }
status: stable
---

# リポジトリのAIツール設定・生成ファイル規約

このリポジトリ自身（AIコーディングツールの設定・プラグイン群）をメンテナンスするための規約。**ユーザーのプロジェクトではなく、このリポジトリ自体の構造**を対象とする。

> **このドキュメントの位置づけ**: `maintenance/plugin/` はリポジトリ直下に置かれ、`skills/plugins/` 配下のプラグイン群とは異なり**意図的に`ai-tools.yaml`へ登録しない**。`ai-tools.yaml`に登録されたプラグインは`.claude-plugin/marketplace.json`（他人がこのリポジトリをmarketplaceとして追加すればインストール可能）とskills-siteの公開カタログの両方に載る。skills-siteは`ai-tools.yaml`登録ルート配下しかスキャンしないため、`ai-tools.yaml`へ登録しない限りエラーにも公開対象にもならない。`maintenance/plugin`はこのリポジトリ以外では意味を持たない内容（`maintenance/scripts/`のパス等が前提）のため、どちらにも載せない。新しいドキュメントをこの下に追加する場合も、`ai-tools.yaml`へは登録しないこと。逆に、`ai-tools.yaml`には登録しつつskills-siteだけから外したい場合は`site/skills-site/site-overrides.yaml`を使う（`.claude/rules/skill-publication.md`参照）。

## SSOT: `ai-tools.yaml`

`registry/ai-tools.yaml` が、「どのAIツールがどのプラグインを持ち、マーケットプレイス定義・スキルカタログがどこにあるか」の単一の情報源（SSOT）。

- 各ツール（`claude-code` / `cline` / `kilo` / `codex` / `copilot` / `cursor` / `antigravity`）ごとに `plugins`（スキルルートとして登録するプラグイン一覧）、`marketplace`（出力先・メタデータ・`sources`）、`workspace_copies`、`skill_catalog`、`readme`（README生成用の説明文）等を持つ
- `readme` の各項目は `path`・`description` と、省略可能な `link`（bool、省略時 `true`）を持つ。`link: false` の項目は README でリンクにせずコード表記で出す。生成しないと存在しないフォルダ（`.clinerules`・`.agents/rules`）に使い、リンク切れを防ぐ。リンクにするかを生成器がディスクを見て決めないのは、端末ごとに生成結果が変わるため。bool 以外の値は生成器がエラーで止める
- `plugins` の `path` は**スキルの実体**を指す。同じスキルルートは 1 つのツールにしか登録できない（skill-tools が重複を拒否する）。他ツールの知識スキルは Claude Code プラグイン `skills/plugins/ai-tools-knowledge` として `claude-code` に登録し、他ツールの `plugins` は空にする。チャットアプリ（ChatGPT・Gemini・Claude）の知識スキルは `chat-skills/_plugin/chat-apps-knowledge` として同じく `claude-code` に登録する。チャットの中で動くスキル `chat-skills/skills/` は登録しない
- `marketplace.sources`（Codex・Copilot）: そのツールのマーケットプレイスに載せるプラグインディレクトリ。各ディレクトリはそのツールのマニフェスト（Codex は `.codex-plugin/plugin.json`、Copilot はルートの `plugin.json`）をプラグインと一緒に持ち、手で保守する。生成器はそれを読んでマーケットプレイスだけを作る。Cursor の `.cursor-plugin/plugin.json` も同じディレクトリに置く（マーケットプレイスは生成しない）
- `workspace_copies`（Cline・Kilo・Antigravity）: ワークスペース直下からしかスキルを読まないツール向けのコピー。`from` のスキルのうちフォルダ名が `include` に合うものを `output_dir` へコピーし、`plugin_json` があれば `output_dir` の親に書く。出力は gitignore 済みで、目印の `.agent-compat-copy` を置く（`find_skill_md_files` はこれがあるディレクトリを走査しない）。clone 直後と知識スキルの編集後に `just agent-compat-sync`（pre-commit も実行する）
- プラグイン一覧は `rglob` 等での自動検出ではなく、`ai-tools.yaml` に**明示的に列挙**する方針（同名プラグインの重複登録などのdriftを防ぐため、人が編集するファイル側にリストを置いてdiffに残す）
- 読み込みは必ず `maintenance/scripts/plugin_meta/util/ai_tools_config.py` の `load_tool(tool_key)` / `load_config()` 経由。`generate_*.py` にパスやメタデータをハードコードしない

## 生成される関係にあるファイル

以下はすべて `ai-tools.yaml` から生成される「派生ファイル」で、ファイル冒頭に `DO NOT EDIT MANUALLY` の注記が入る。**直接編集せず、`ai-tools.yaml` を直して再生成する**。

| 生成物                                                            | 生成スクリプト                     |
| ----------------------------------------------------------------- | ---------------------------------- |
| `.claude-plugin/marketplace.json`（Claude Code）                  | `generate_marketplace.py`          |
| `.agents/plugins/marketplace.json`（Codex）                       | `generate_codex_marketplace.py`    |
| `.github/plugin/marketplace.json`（Copilot）                      | `generate_copilot_marketplace.py`  |
| `.cline/skills/` ほか `workspace_copies` の出力（gitignore 済み） | `generate_workspace_copies.py`     |
| `.claude-plugin/skill-catalog.json`                               | `generate_skill_catalog.py`        |
| 各プラグインの `skills/CATALOG.md`                                | `generate_skills_catalog_md.py`    |
| `README.md` の `<!-- BEGIN/END: ai-tools-section -->` 節          | `generate_readme_tools_section.py` |
| `skills/README.md` のプラグイン一覧                               | `generate_skills_plugin_index.py`  |

いずれも `maintenance/scripts/plugin_meta/generate/generate_*.py` にあり、`from plugin_meta.util.ai_tools_config import REPO_ROOT, load_tool` で設定を読み、対象ファイルを**丸ごと再生成**（マージではない）する。

`AGENTS.md` から派生する `.clinerules/*.md`・`.github/instructions/*.instructions.md`・`.agents/rules/*.md` は、ここ（`maintenance/scripts`・lefthook）では生成しない。`AGENTS.md` を1つ変えるたびに大量の生成差分がコミットに混ざるのを避けるため、[tools/coding-agent/agents-rules](../../tools/coding-agent/agents-rules/README.md) CLI に切り出して手動実行にした（出力先は引き続き `ai-tools.yaml` の `rules_from_agents_md` / `instructions_from_agents_md` を読む）。

補足で `site/skills-site/scripts/source-registry.mjs` も `ai-tools.yaml` から公開対象を導出する（詳細は`.claude/rules/skill-publication.md`参照）。

## 再生成方法

`maintenance/scripts/justfile` にレシピが揃っている（`maintenance/scripts`をcwdとして実行される想定）。

```
just --justfile maintenance/scripts/justfile marketplace              # .claude-plugin/marketplace.json
just --justfile maintenance/scripts/justfile codex-marketplace
just --justfile maintenance/scripts/justfile copilot-marketplace
just --justfile maintenance/scripts/justfile skill-catalog
just --justfile maintenance/scripts/justfile skills-catalog-md
just --justfile maintenance/scripts/justfile readme-tools-section
just --justfile maintenance/scripts/justfile skills-plugin-index
just --justfile maintenance/scripts/justfile generate                 # 上記すべてをまとめて実行
just --justfile maintenance/scripts/justfile skill-versions            # meta.versionが空のSKILL.mdに1.0.0を補完
```

**手で毎回叩く必要は基本ない** — `lefthook.yml` の `pre-commit` に、関連ファイルのglobをトリガーとして各レシピが登録済み（例: `**/.claude-plugin/plugin.json` か `ai-tools.yaml` の変更で `marketplace` レシピが自動実行され、`stage_fixed: true` で再生成結果がそのままコミットに含まれる）。コミット時に生成物がstaleにならない設計なので、通常はコミットに任せればよい。手動実行が要るのは、コミット前に生成結果を確認したい場合や、コミットを跨がず単発で確認したい場合。

## 新しいClaude Codeプラグインを追加する手順

`skills/plugins/` に足す場合の手順。`tools/`・`agent-compat/`・`workflow/`・`chat-skills/` の `_plugin/` に足す場合は、パスを読み替え、3 の `skills-plugin-index` は `skills/` 側の変更があるときだけ行う。

1. `skills/plugins/<name>/.claude-plugin/plugin.json`（`name`/`version`/`description`）と、必要なら `skills/plugins/<name>/skills/<skill>/SKILL.md` を作成
2. `ai-tools.yaml` の `tools.claude-code.plugins` に `- path: skills/plugins/<name>` / `kind: plugin` / `skills_layout: subdir` を追記（**アルファベット順**を維持。慣習であり、記載順が生成物の表示順になるため`yaml-keys-check`の対象外）
3. 両側の入力を作業ツリーに揃え、`skills-plugin-index` を実行する。登録一覧は `registry/ai-tools.yaml`、名前と説明は各 Claude manifest が正本。未登録ディレクトリや欠落はエラーになる。
4. registry を変更した場合はアンブレラ側で先にステージし、`skills` 側で manifest と README を確認・ステージ・コミットする。その後アンブレラ側で registry、生成物と skills gitlink をコミットする。削除・移動や registry のみの変更も同じ順序で扱う。
5. `.claude-plugin/marketplace.json` と `.claude-plugin/skill-catalog.json`、対象プラグインの `skills/CATALOG.md` を再生成する。

一覧はサブモジュールにあるためフックが他リポジトリを自動ステージすることはない。両側の入力に未ステージ変更や未追跡ファイルがある場合、または一覧がインデックスと一致しない場合はコミットを拒否する。再生成して差分を確認し、上記順序で収録する。

Codex/Copilot のマーケットプレイスに載せる場合は、プラグインディレクトリにそのツールのマニフェストを置き、該当ツールの `marketplace.sources` に追記してから再生成する。Cline・Kilo・Antigravity に見せる場合は `workspace_copies` の `include` を広げる。

## 落とし穴

- `ai-tools.yaml` を更新せずにプラグインフォルダだけ作っても、マーケットプレイスやスキルカタログには載らない（`generate_*.py`は`ai-tools.yaml`列挙分しか見ない）
- 生成ファイルを直接編集しても、次のコミットでlefthookが上書きする
- `skills_layout` は `subdir`（`<plugin>/skills/`配下にSKILL.md）と `direct`（`<plugin>`直下にSKILL.md）の2種類。現在の登録はすべて `subdir`
- `workspace_copies` の出力（`.cline/skills/` 等）を直接編集しても、次の `just agent-compat-sync` で消える。編集は `skills/plugins/ai-tools-knowledge` 側で行う

## 関連

- [repo-ssot-pattern](./repo-ssot-pattern.md) — `ai-tools.yaml`というSSOTが従う設計パターン全体
- [lefthook-automation](./lefthook-automation.md) — 生成物の再生成をコミット時に自動実行する仕組み
- [skill-md-commits](./skill-md-commits.md) — `SKILL.md`コミット時のpre-commitフック（catalog再生成を含む）
- [claude-code-first-skills](./claude-code-first-skills.md) — `skills_layout`の意味、他ツールへのポート方針
- `.claude/rules/ai-tools-config.md` — このSSOT運用のルール本文（AIエージェント向け、パス限定なし）
- `.claude/rules/skill-publication.md` — `skills-site`側の公開規約（`ai-tools.yaml`からの導出、ZIP生成時の除外規則等）
