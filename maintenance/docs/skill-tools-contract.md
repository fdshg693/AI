---
type: Design Decision
title: skill-toolsが前提とするリポジトリ規約
description: "Explains that tools/skill-tools is the CLI that makes this whole repository searchable and loadable as a skill/tool catalog (skills list, skills install/skills installed/skills update/skills remove, index build/search, list-docs/integrations-tools), and which repo files and item conventions it reads as its input contract — ai-tools.yaml plugin roots and skills_layout, SKILL.md frontmatter name/description/meta.status, site/skills-site/site-overrides.yaml exclusions, repo-tools.yaml install commands and description locators, repo-hooks.yaml and the agent-tooling hook catalog.json, repo-templates.yaml and each template.toml, device-setup.yaml, the bundle copy policy in tools/skill-tools/.gitignore and .skill-tools, and each skill's repo-notes/ folder and CHANGELOG.md (what to write there and why it is not installed). Use when adding/moving a plugin, skill, tools/ CLI, hook, or template and wanting it to show up in skill-tools, when deciding whether a skill change belongs in its CHANGELOG.md, when skill-tools skills list/search/skills install fails with a catalog error, or when changing any of those files' shape."
tags: [tools, skills, repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-09-27T00:00:00Z }
status: stable
---

# skill-toolsが前提とするリポジトリ規約

## 何のためのツールか

`tools/skill-tools`（CLI名 `skill-tools`）は、このリポジトリ全体を1つのカタログとして扱い、**別のプロジェクトや別の環境から、ここにあるスキル・ツールを探して取り込む**ためのCLIである。

| 目的               | コマンド                                                                                                                                                                                                                             |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| スキルを一覧する   | `skill-tools skills list`                                                                                                                                                                                                            |
| 横断検索する       | `skill-tools index build` → `skill-tools index search --query`（スキル・配布するフック・CLIツール・テンプレート。`--kind` で絞る）                                                                                                   |
| スキルを配置する   | `skill-tools skills install` / `skills installed` / `skills update` / `skills remove`、手で置いたスキルの取り込みは `skills installed --unmanaged` → `skills adopt`（`skills install self` で skill-tools 自身のコンパニオンスキル） |
| CLIツールを扱う    | `skill-tools tools list` / `tools install`                                                                                                                                                                                           |
| フックを扱う       | `skill-tools hooks list` / `install` / `installed` / `update` / `remove`                                                                                                                                                             |
| テンプレートを扱う | `skill-tools templates list` / `install` / `installed` / `update` / `diff` / `remove`（記録は導入先の `skill-tools.templates.lock`）                                                                                                 |
| 最新か確かめる     | `skill-tools status`（`--offline` で手元の drift だけ、`--all-projects` で台帳の全スコープ。何も変更しない）                                                                                                                         |
| 設定の不足         | `skill-tools doctor`（この端末に足りない API キー・設定ファイル・前提 CLI。何も変更しない）                                                                                                                                          |
| インストール数     | `skill-tools projects report`（スキル・フックごとの今の導入数・管理外のコピー・累計回数。この PC だけ。呼び出し回数ではない）                                                                                                        |
| 使った場所の台帳   | `skill-tools projects list` / `scan` / `prune` / `forget`（skill-tools を使ったプロジェクトの一覧。この PC だけ）                                                                                                                    |
| フィードバック     | `skill-tools feedback add <対象>` で記録、`skill-tools feedback list` / `feedback resolve`（対象の版と修正済みかの確認・記録）。届いた分も読むのは `feedback list --cloud`（0.35.0 以降。AWS の権限が要る）                          |

取得元（source）はローカルclone（`source.type: local`）か GitHub（`source.type: github`、既定は `fdshg693/ai@main`）で、どちらでも同じ規約でリポジトリを読む。CLIの使い方・設定・終了コードの詳細は [tools/skill-tools/README.md](../../tools/skill-tools/README.md)（入口）と [tools/skill-tools/docs/](../../tools/skill-tools/docs/)（詳細。新しいコマンド・設定の説明もここに書く）と、コンパニオンスキル `tools/_plugin/my-tools/skills/skill-tools-cli` が正本である。このドキュメントは「**skill-tools が読めるように、リポジトリ側が何をどう置いているか**」だけを扱う。

## 前提: 探索範囲は登録済みのものだけ

skill-tools はディレクトリを総なめして `SKILL.md` を拾うのではない。**SSOTファイルに登録された場所だけ**を読む。したがって「作ったのに `skill-tools skills list` に出ない」は、ほぼ必ず登録漏れか規約違反である。

- `maintenance/plugin/` のようにSSOTへ意図的に載せていない領域は対象外（[ai-tools-config](./ai-tools-config.md)参照）。
- source・index・配置先をCWDやコード位置から推測しない。どのリポジトリを読むかは設定ファイルで明示する。
- 配置先のルートと、プロジェクトの `skill-tools.yaml` を探す場所は「スコープ」で決まる。既定のスコープは CWD のプロジェクトで、`--project-dir <path>` を付けると指定したディレクトリになる（manifest もそのルートの `.skill-tools/` に置く）。`--project-dir` を付けたときは CWD の `skill-tools.yaml` を読まない。`--config` / `SKILL_TOOLS_CONFIG` を使うとスコープ側の yaml も読まない（単一ファイルの契約のまま）。
- `--global` はユーザー全体のスコープで、ルートはホーム、配置先はホーム相対の `global_destination`（target ごとに上書き可、既定 `.claude/skills`）。プロジェクトの `skill-tools.yaml` は読まない（どこから実行しても同じ結果）。manifest・journal は `~/.skill-tools/` ではなく `SKILL_TOOLS_HOME/global`（無ければ Windows は `%LOCALAPPDATA%\skill-tools\global`、それ以外は `$XDG_STATE_HOME/skill-tools/global`）に置く。キャッシュ領域には置かない。
- ホーム、またはその祖先をプロジェクトのルートにした `skills install` / `skills update` は終了コード `2` で止め、`--global` を案内する（同じファイルを2つの manifest が管理するのを防ぐ）。`skills installed` / `skills remove` は移行のため止めない。

## 入力契約（リポジトリ側が守るもの）

**canonical ID の変更（2026-11 の再編）**: canonical ID はリポジトリ相対パスなので、`claude-plugins/` → `skills/plugins/`・`tools/_plugin/` の移動で全スキルの ID が変わった。他プロジェクトの `.skill-tools/manifest.json` は旧 ID を記録しているため、`skills update` は「カタログから消えたスキル」として警告し、配置を残したまま更新しない。移行は `skills remove <旧 ID>` のあと新 ID で `skills install` し直す。`skill-tools feedback add` の保存先はスキル名単位なので、名前を変えたスキル（`copilot-writing-plugins`・`copilot-writing-skills`）以外は影響しない。

SSOT yaml は `registry/` に置く。skill-tools は `registry/<name>` を先に探し、無ければ source ルートの `<name>` を読む（`skill_tools/registry.py`）。yaml 内のパスはどちらに置いてもリポジトリルート相対。`registry/` を知らない旧版 skill-tools のために、`ai-tools.yaml`・`repo-tools.yaml`・`repo-hooks.yaml` はルートにも生成コピーを置く（`maintenance/scripts/plugin_meta/generate/generate_registry_compat.py`。pre-commit が再生成する）。旧版の利用者がいなくなったら生成器ごと消す。

### 1. `ai-tools.yaml` — スキルの探索ルート

`tools.<tool>.plugins[]` の各エントリがスキルの探索ルートになる（実装: `skill_tools/catalog/`）。

- `path` はリポジトリ相対の安全なパス。
- `skills_layout` は必須で、`subdir`（`<path>/skills/*/SKILL.md`）か `direct`（`<path>/*/SKILL.md`）。
- 同じルートを複数エントリで登録するとエラー。1つの `SKILL.md` が複数ルートに属してもエラー。
- ルート配下の `SKILL.md` がすべてカタログに入る。canonical ID はリポジトリ相対の `SKILL.md` パス（例: `skills/plugins/coding/skills/testing/SKILL.md`）。

新しいプラグインやスキルルートを足すときは、[ai-tools-config](./ai-tools-config.md) の手順どおり先に `ai-tools.yaml` を更新すれば skill-tools にも自動で載る。

### 2. `SKILL.md` frontmatter — カタログ・検索のメタデータ

カタログ化の時点で次を検証し、違反があれば `skills list` / `skills install` / `index build` 全体が終了コード `2` で止まる。1スキルの不備がリポジトリ全体の利用を止める点に注意する。

- frontmatter が YAML mapping として存在すること
- `name`・`description` が空でない文字列であること
- `meta` があるなら mapping であること（`meta.status` は表示・検索結果の `status` に使う）
- `meta.version` は無くてもよい。文字列のときだけスキルの版として読み、manifest・`skill-tools.lock` に記録して `skills install` / `skills update` の出力に出す（`1.2.0 -> 1.3.0`）。数値（引用符なしの `1.2`）や空は版なしとして扱い、エラーにはしない。更新の要否は版ではなくファイルの hash で決めるので、版の上げ忘れでも更新は漏れない（このリポジトリでは `check_skill_version_bump.py` が pre-commit で版の更新を強制している）
- `meta.needs_skills`・`meta.needs_hooks` は無くてもよい。カンマ区切りの文字列のときだけ、そのスキルに必須の部品として使う。`skills install` は一緒に入れ（フックは登録までする）、`status`・`skills sync` なども不足の判定に使う（[needs.md](../../tools/skill-tools/docs/needs.md)）。文字列でなければ無いものとして扱う。名前の正しさは skill-tools ではなく `check_needs.py` が検査する

検索用インデックスの埋め込み入力は `name` と `description` だけで、本文はローカルのlexical検索（BM25）にのみ使う。つまり **`description` の書き方がそのまま意味検索の当たりやすさになる**。書き方は `skills/plugins/cc-knowledge/skills/writing-skill/bestpractices.md`、`meta:` フィールドは [skill-meta-fields](./skill-meta-fields.md) に従う。

フック・ツール・テンプレートも同じインデックスに入り、それぞれの名前と `description` が意味検索と語彙検索の入力になる（`OPENROUTER_API_KEY` が無い環境では語彙検索だけなので、探す人が使う語をそのまま入れる。ツールとテンプレートは、フォルダ直下の `README.md` も語彙検索に使う。README は埋め込み API に送らない）。`hook.yaml` の `description` と、`repo-tools.yaml` の locator が指す概要、`template.toml` の `description` は、一行で何ができるかが分かるように書く。スキルと違い、フック・ツール・テンプレートのカタログが読めないときは、`index build` は警告してその種類だけを飛ばす。

### 3. `site/skills-site/site-overrides.yaml` — 公開除外

skills-site と同じ除外設定を skill-tools も尊重する。`exclude.sources`（ソースID単位）と `exclude.skills`（canonical ID単位）に挙げたものはカタログから外れる。ファイルが無ければ何も除外しない。`ai-tools.yaml` に残したまま外部から見せたくないスキルはここに書く。

### 4. `repo-tools.yaml` — CLIツールの一覧とインストール

`tools list` / `tools install` は `repo-tools.yaml` の全エントリを対象にする（`release` の値は見ない）。

- `path` は実在するツールフォルダであること。
- `install` はリポジトリルートで実行されるコマンド文字列（`uv tool install --editable tools/...` 等）。リポジトリ相対パスを使うため、`tools install` は local source でのみ動く。
- `description` は概要の取得元 locator（例: `tools/llm/aim/package.json#description`）。検索の入力にもなる。壊れていると `tools list` がエラーで止まり、`index build` はツールを全件飛ばす。

登録ルールと整合チェックは [repo-tools-config](./repo-tools-config.md)、概要・版数のSSOTは [tool-conventions](./tool-conventions.md) を参照。

### 5. `repo-hooks.yaml` と `catalog.json` — エージェントフック

`hooks` サブコマンドは`registry/repo-hooks.yaml`（`version: 1` と `catalog`）が指すフックカタログを読む。カタログは `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/catalog.json` で、agent-tooling のビルドが各 `scenarios/<id>/hook.yaml` と生成ファイル一覧から作る（手編集しない）。流れと設計判断は [hook-distribution](./hook-distribution.md)。

- `repo-hooks.yaml` の `catalog` はこのファイル相対、カタログ内のパスはカタログのディレクトリ相対。カタログが参照するファイルはすべてコミット済みの生成物であること（GitHub source はツリー上のファイルしか取れない）。
- `repo-hooks.yaml` が無い source は「フック0件」でエラーにしない。形式違反・参照切れは終了コード `2`。
- `hook.yaml` の `distributable: false` は外部配布しない（`hooks list --all` でだけ見える）。`requires_tools` は `repo-tools.yaml` のキー。
- `schemaVersion` は 2。版 2 で、フックのエージェントごとに `onError`（`pass` / `deny`）が必須になった。`skill-tools` は 0.36.0 から版 1 と 2 を読み、それより前の版は版 2 で `hooks` のコマンドが終了コード `2` になる。GitHub source は `main` を読むので、版を上げた変更を push する前に、使う端末の skill-tools を上げておく。
- `onError: pass` のフックは、ファイルが無くてもツールを止めないコマンドで登録する。版 1 では `deny` かどうか分からないので、コマンドを変えない。形は [docs/hooks.md](../../tools/skill-tools/docs/hooks.md#ファイルが無いとき)。同じ形を `agent-hook-kit snippet` も作るので、両方のテストの期待値を一緒に直す。
- カタログの形（`schemaVersion`）を変えたら、`tools/skill-tools/skill_tools/hooks/catalog.py` とテストも同時に直す。

フックの記録は manifest schema v2 の `hooks` 配列に入る（スキルは `entries`）。v1 manifest はそのまま読めて次の書き込みで v2 になる。v2 manifest を知らない古い skill-tools は「unsupported」として変更を拒否するので、利用者側で skill-tools を更新してもらう。

### 6. `repo-templates.yaml` と `template.toml` — テンプレート

`templates` の各コマンドと検索は、`registry/repo-templates.yaml`（`version: 1` と `root`）が指すフォルダの `<root>/<name>/template.toml` を読む（実装: `skill_tools/templates/catalog.py`）。`template.toml` の項目・ファイルの 3 種・glob の規則の正本は [templates/core/VERSIONING.md](../../templates/core/VERSIONING.md)。

- テンプレートを足しても `repo-templates.yaml` は変えない。`template.toml` があるフォルダがテンプレートになる。ルートへの生成コピーは作らない（`registry/` を知らない版は `templates` を持たない）。
- `repo-templates.yaml` が無い source は「テンプレート0件」でエラーにしない。形式違反と、`root` に `template.toml` が 1 つも無いとき（`templates` サブモジュールが未初期化）は終了コード `2`。
- 検証は templates 側の `check_template_versions.py` とは別の実装で行う。skill-tools は導入を誤らせる不備だけをエラーにし、当たるファイルの無い glob や CHANGELOG の形式は見ない。
- 取り込みの判定・衝突・lock の形の正本は [docs/templates.md](../../tools/skill-tools/docs/templates.md)。`sectioned` の境界の見出し `## 導入先固有の運用` と CHANGELOG の `### 導入先の作業` は skill-tools が文字列で探すので、`VERSIONING.md` と片方だけ変えない。
- glob の規則を変えるときは、`VERSIONING.md`・`check_template_versions.py`・`catalog.py` と両方のテストを同時に直す。ずれると、検査を通ったファイルが配られない。
- `[bundle]`（`skills`・`hooks`・`tools` の名前の配列）は 0.30.0 から読む。`templates install` がスキルとフックをスキルの必須（`needs_*`）と同じ仕組みで入れ、`status`・`skills sync`・`hooks sync` も見る（[needs.md](../../tools/skill-tools/docs/needs.md#テンプレートが同梱する部品)）。形式は templates 側の `check_template_versions.py`、**名前が実在するかはアンブレラの `check_needs.py`** が検査する。templates リポジトリだけでは、スキル・フック・ツールの一覧が分からないため。
- `template.toml` に項目を足す・形を変えるときは、読める skill-tools を先に配る。`schema` が `1` 以外のものが 1 件でもあると、全テンプレートがエラーになる。知らないキー（トップレベル）は 0.26.1 から警告して無視し、それより前の版ではエラーになる。無視されては困る変更では `schema` を上げる。

### 7. `device-setup.yaml` — 端末に必要な設定

`doctor` と、`skills`・`hooks`・`tools` の導入時の警告が読む（実装: `skill_tools/device_setup/`）。書き方の正本は [device-setup](./device-setup.md)。`registry/` にだけ置き、ルートへの生成コピーは作らない（読むのは `registry/` を知る版だけ）。

- ファイルが無い source では `doctor` が「何も調べていない」と警告し、`--exit-code` では失敗にする。導入時の警告は黙って省く。
- 知らないチェックの種類・`when` の条件は、その項目だけ `unknown` にして続ける。知らないキーは無視する。`version` が `1` 以外なら終了コード `2`。
- 必須の項目の `unknown` は `--exit-code` で失敗になる。種類を増やすときは、読める skill-tools を先に配る。
- `covers.tools` は `repo-tools.yaml` のキー、`covers.env` はスキルの `meta.requires_env` と突き合わせ、入れたものに関係する項目を選ぶ。
- `id: skill-tools-config` だけは、yaml のパスではなく実際に読むグローバル設定の場所で判定する。この `id` は変えない。

### 8. バンドルコピーの除外/包含ポリシー

`skills install` はスキルフォルダを丸ごとコピーするため、何を同梱するかをリポジトリ側で決めている。

1. 組み込み既定除外（`.venv/`・`node_modules/`・`__pycache__/`・`.env`・スキル直下の `CHANGELOG.md` など。全件は [bundle-policy.md](../../tools/skill-tools/docs/bundle-policy.md)）
2. `tools/skill-tools/.gitignore` による除外
3. `tools/skill-tools/.skill-tools` の `include:` による復帰（出荷時は `uv.lock` のみ）

スキルに同梱物を足すときは、「git管理されているか」「このポリシーで落ちないか」を確認する。`uv run --project` で同梱CLIを動かすスキルが `uv.lock` をコミットしているのはこのためである。

### 9. スキルの `repo-notes/` — リポジトリごとのメモ

スキルのフォルダの `repo-notes/<repo_id>/<名前>.md` は、そのスキルを使うリポジトリごとのメモとして扱う（0.44.0 から。試験的）。導入先には自分の `repo_id` の分と、設定 `repo_notes.include` で選んだ分だけが入る（[configuration.md](../../tools/skill-tools/docs/configuration.md#repo_notes)）。

- 使ってよい条件・書き方・棚卸しの基準の正本は [repo-notes.md](../../tools/skill-tools/docs/repo-notes.md)。
- 読むのは `skill-tools notes list` / `notes show`（0.46.0 から）。source を直接読むので、導入していないスキルやほかのリポジトリの分も読める。
- 置くのは `<repo_id>`（小文字の `owner/repo` など）のフォルダの直下の Markdown だけ。サブフォルダを作らない。ほかの置き方・ほかの種類のファイルは配らない。
- `repo-notes/` の下の `SKILL.md` は、スキルとして登録しない。
- メモだけの変更では `meta.version` を上げない。上げると、そのスキルを入れた全リポジトリに更新が届く。
- **`tools/skill-tools/.gitignore` の `repo-notes/` の行を消さない。書き方も変えない。** `repo-notes/` を知らない 0.43.x 以前の skill-tools も source のこの行を読むので、これがあればメモを 1 つも配らない。消すと、全リポジトリのメモをすべての導入先に配る。`/repo-notes/` と書くと、古い版は安全でないパターンとして止まる。新しい版は、この行だけをメモに効かせない。
- このリポジトリは公開なので、push したメモは、フォルダ名のリポジトリ名も含めて公開される。
- 自分の分だけに絞るのは skill-tools だけ。Claude Code のプラグインとして入れると、スキルのフォルダがそのままコピーされ、全リポジトリのメモ（と `CHANGELOG.md`）が入る。`repo-notes/` の下の `SKILL.md` は、スキルとして登録されない（2026-12-28 に Claude Code 2.1.354 で、相対パスと `git-subdir` の両方の source を確認）。公開済みの内容なので、外す仕組みは作らない。
- 公開サイト（skills-site）には、メモを載せないと決めた。変更するまでは、全リポジトリのメモが一覧と ZIP に入り、`repo-notes/` の下の `SKILL.md` も独立したスキルとして公開される。変更は [site のプラン](../../site/plans/hide-repo-notes.md)で行う。`CHANGELOG.md` は載せたままにする。

### 10. スキルの `CHANGELOG.md` — 変更履歴

`SKILL.md` と同じフォルダの `CHANGELOG.md` は、導入先に配らない（0.39.0 から）。`skills update` が source から読み、導入済みの版より後、新しい版までの内容を表示する。`references/` などの下にある `CHANGELOG.md` は、ふつうの同梱ファイルとして配る。

**置くかどうか**

- 任意。使う側の対応や判断が変わる変更があるスキルにだけ置く。無いスキルでも、`skills update` は変わったファイルを、`skills diff` は本文の差分を出す。
- 載せるのは、使う側の対応や判断が変わる変更だけ（手順・前提・必要な版の変更、できることの追加や削除など）。誤字や言い回しの修正は載せない。載っていない版があるのは正常。

**書き方**

形は [テンプレートの CHANGELOG](../../templates/core/VERSIONING.md#changelog-の書き方) とそろえる。実例は [skill-tools-cli の CHANGELOG.md](../../tools/_plugin/my-tools/skills/skill-tools-cli/CHANGELOG.md)。

- 見出しは `## X.Y.Z - YYYY-MM-DD`。新しい版を上に書き、同じ版を 2 回書かない。形が違う見出しの版は、`skills update` が黙って飛ばす。
- `CHANGELOG.md` のあるスキルの `meta.version` は `X.Y.Z` だけにする（`-beta` などを付けない）。ほかの形だと版を比べられず、内容が表示されない。
- 載せる変更をしたら、同じコミットで `meta.version` を上げ、その版の見出しを足す。`meta.version` より新しい版の見出しは書かない。その版に上がるまで表示されない。
- 見出しの形・日付・順番・重複と `meta.version` との関係は、pre-commit と CI が検査する（[直し方](./skill-md-commits.md#changelogmdの検査で止まったときの直し方)）。見出しの書き忘れは、載せない版と区別できないので検査しない。
- 使う側のリポジトリで作業が要るときは、`### 導入先の作業` に手順を書く。
- `CHANGELOG.md` だけの変更では `meta.version` を上げない。配らないファイルなので、導入先に更新は起きない。

## 変更時のチェック

| 変更内容                                 | 確認すること                                                                                             |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| プラグイン・スキルルートの追加/移動      | `ai-tools.yaml` の `path` / `skills_layout`、`skill-tools skills list`                                   |
| スキルの追加/移動/リネーム               | frontmatter の `name`/`description`                                                                      |
| スキルを外部に見せたくない               | `site/skills-site/site-overrides.yaml`                                                                   |
| `tools/` にCLIを追加                     | `repo-tools.yaml` の `path`/`install`/`description`、`tools list`                                        |
| スキルに `repo-notes/` を足す            | `tools/skill-tools/.gitignore` に `repo-notes/` の行が残っていること、公開してよい内容か                 |
| 使う側の対応や判断が変わるスキルの変更   | そのスキルの `CHANGELOG.md` に、上げた `meta.version` の見出しと内容を足したか（10 節）                  |
| スキルに同梱ファイル（lockfile等）を足す | `tools/skill-tools/.gitignore` と `.skill-tools` の `include:`                                           |
| フックの追加/変更                        | `hook.yaml` と `build/entries.py` の `ENTRIES`、`generate` 後の `catalog.json`、`skill-tools hooks list` |
| テンプレートの追加/変更                  | `template.toml` と `CHANGELOG.md`（`templates/core/VERSIONING.md`）、`skill-tools templates list`        |
| 端末側の設定が要るものの追加/変更        | `registry/device-setup.yaml`、`skill-tools doctor --all`                                                 |
| これらのファイルの**形**を変える         | `tools/skill-tools/skill_tools/` の読み取り実装とテストも同時に直す                                      |

ローカルで確かめるには、source を local にした設定で次を流す。

```powershell
skill-tools skills list --source local --repo C:\C\ai
skill-tools tools list --source local --repo C:\C\ai
skill-tools hooks list --source local --repo C:\C\ai --all
skill-tools templates list --source local --repo C:\C\ai
uv run pytest tools/skill-tools/tests
```

GitHub source の利用者は main に push された内容を読むため、規約違反を push すると外部の `skill-tools` 利用が止まる。

## 関連

- [ai-tools-config](./ai-tools-config.md) — `ai-tools.yaml` と生成物
- [repo-tools-config](./repo-tools-config.md) — `repo-tools.yaml` の登録と検査
- [tool-conventions](./tool-conventions.md) — ツールの版数・概要・`--version`規約
- [skill-meta-fields](./skill-meta-fields.md) — `SKILL.md` の `meta:` フィールド
- [skill-tool-relations](./skill-tool-relations.md) — スキル↔ツールの依存グラフ
- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT+再生成の方針
- [hook-distribution](./hook-distribution.md) — フックの正本・生成・配布と自己インストール
- `docs/integrations/cli-tools.md` — 利用者側から見た skill-tools の導入手順
