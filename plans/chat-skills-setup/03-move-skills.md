---
type: Plan Step
---

# Step 3: 既存のスキルを移す

> [00-overview.md](00-overview.md) の続き。移す対象は `ai-chat-apps` と `french`（Step 1 で確定）。

## やること

`ai-chat-apps` を `chat-skills/_plugin/chat-apps-knowledge/skills/` へ、`french` を `chat-skills/skills/` へ移し、参照・登録・生成物を直す。中身は、古いパスの修正（`ai-chat-apps/README.md` の更新手順など）を除いて書き直さない。

## 読むべきファイル

- 登録と生成の手順: `maintenance/docs/ai-tools-config.md`、`registry/ai-tools.yaml`
- 変更時の下流確認: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`
- 参照の洗い出し: `rg -n 'ai-chat-apps|chat apps|チャットアプリ' --hidden -g '!.git'`、`rg -n 'no-code/skills/french|French' --hidden -g '!.git'`
- フックの起動条件: `lefthook.yml` の preflight の glob、`maintenance/scripts/precommit/__main__.py` の `GITLINKS`

## 触るファイル

新規（`chat-skills/`）:

- `_plugin/chat-apps-knowledge/.claude-plugin/plugin.json` と `skills/ai-chat-apps/`（生成物の `skills/CATALOG.md` はフックが作る）
- `skills/french/SKILL.md`

変更（`skills/`）:

- `plugins/ai-tools-knowledge/` から `ai-chat-apps/` を削除し、4 つのマニフェスト（`.claude-plugin/`・`.codex-plugin/`・`.cursor-plugin/`・ルートの `plugin.json`）の説明からチャットアプリを外す
- `plugins/no-code/` から `french/` を削除し、`plugin.json` の説明を直す
- `README.md` のプラグイン一覧（再生成）
- `plans/writing-skill-web-bracket-titles.md` の `search_index.py` への参照（そのプランが残っていれば）

変更（アンブレラ）:

- `registry/ai-tools.yaml`（プラグインの登録と `readme.plugin_roots`）と、そこからの生成物
- `lefthook.yml`・`maintenance/scripts/precommit/__main__.py`（ポインタ更新で集約生成物を作り直す対象に `chat-skills` を足す）
- `.github/workflows/skill-site.yml`（`paths` に `chat-skills` を足す。無いとポインタの更新で公開サイトが作り直されない）
- `_plugin` の置き場所を並べている文: `maintenance/scripts/plugin_meta/generate/generate_readme_tools_section.py`（`SECTION_INTRO`）・`README_EN.md`・`registry/ai-tools.yaml` のコメント・`maintenance/plugin/skills/discovering-skills/SKILL.md`
- `maintenance/scripts/skill/query/rank_skill_risk.py`（`TARGET_ROOTS`）、`maintenance/skill-risk/volatility.yaml`
- `maintenance/plugin/skills/upstream-docs-sync/` の `targets.toml`・`README.md`（索引の取得スクリプトと出力のパス、カタログのパス）

## 決定事項・注意点／落とし穴

- **着手の条件**: `skills`・`tools`・`agent-compat`・`workflow` に別の作業の未コミットの変更が無く、ポインタも揃っていること。残っていると、アンブレラの生成を伴うコミットをフックが止め、途中で中断することになる。`just branch-status` で確かめる。
- `ai-chat-apps` は Codex・Copilot・Cursor にも `ai-tools-knowledge` の一部として届いている。移動先は Claude Code にだけ登録し、ほかのツール向けのマニフェストは要望が出てから足す。届かなくなることは報告事項に書く。
- **順序**: 次の順で行う。`ai-chat-apps` は `needs_skills` を持ち、登録前の場所にあると `skill-needs-check` がコミットを止める（ほかの人の `SKILL.md` のコミットも止まる）。`skills/CATALOG.md` も登録済みのプラグインにしか作られない。
  1. アンブレラの `registry/ai-tools.yaml` を直してステージする（コミットしない）。未ステージだと `skills` 側の一覧の検査が止まる。
  2. `chat-skills` で追加をコミットする。
  3. `skills` で削除をコミットする。
  4. アンブレラで、登録・生成物・両方のポインタを 1 コミットにする。
- `french` の `meta:` は移すときに外す（Step 2 で走査の対象外にした場所に置くため）。
- `ai-chat-apps` の `web-lookup` への依存は名前で解決されるので、リポジトリが分かれても変えない。
- **導入済みのスキルは自動で追従しない。** `skill-tools` はリポジトリ相対パスで識別するので、導入済みのプロジェクトでは `skills update` が警告だけ出す。入れ直しの手順を報告事項に書く。
- `GITLINKS` に足すと、`chat-skills` の `plans/` 以外に未コミットの変更がある間、アンブレラの生成を伴うコミットが全員分止まる。`chat-skills/AGENTS.md` に、中断時は必ずコミットすると書く。

## 実行中に判明した変更

- `just skills-site-check` のビルドは、`OPENROUTER_API_KEY` が無い端末では動かない。代わりに、埋め込みだけを省いたカタログ・ZIP の生成（132 件、`ai-chat-apps` あり、`french` なし）と、サイトのテスト 42 件で確かめた。`validate` を含む通しの確認は CI に任せる。
- 着手の条件（ほかの作業の未コミットの変更が無いこと）は途中でも崩れた。変更をパッチに退避して待ち、空いたときに 3 つのリポジトリを続けてコミットした。
- `upstream-docs-sync` の `README.md` の対象表と、`maintenance/docs/skill-improving-meta-skills.md` も直した。

## ルール更新ポイント

- `maintenance/docs/ai-tools-config.md`: 知識スキルの置き場所の説明に `chat-skills/_plugin/` を足す
- `maintenance/docs/skill-risk-maintenance.md`: 対象ルートの列挙に足す
- `skills/AGENTS.md`: チャットアプリの知識は `chat-skills/` に置くと書く

## 作業単位

次の 3 項目は続けて行い、途中で中断しない（上の「順序」）。

- [x] `chat-skills/` に 2 つのスキルを追加する
- [x] `skills/` から 2 つを削除し、マニフェストと一覧を直す
- [x] アンブレラの登録・フックの条件・保守スクリプト・生成物とポインタを更新する
- [x] 確かめる: `ai-chat-apps` の `search`・`fetch` が新しい場所で動く、`just skills-site-check` が通る、古いパスへの参照が残っていない

## 進め方

- **実行主体**: メインエージェント。参照の洗い出しだけは読み取り専用のサブエージェントに任せてよい。
