---
type: Plan Step
status: implementing-done
---

# Step 2: skill-tools で一覧・検索する

## やること

skill-tools が `registry/repo-templates.yaml` → `templates/core/*/template.toml` を読み、`templates list` と `index build` / `index search --kind template` で扱えるようにする。ファイルは書き込まない。

- `templates list [--json]`: 名前・版・既定の導入先・説明
- 検索: `canonicalId` はテンプレート名。本文検索の対象は名前・説明・`README.md`

## 読むべきファイル・実行推奨Grep

**カタログの読み方を合わせるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/hooks/catalog.py` — registry の入口、未登録の source は 0 件、厳格な検証（未知のキー・危険なパス）
- 読む: `tools/skill-tools/skill_tools/registry.py`・`source/__init__.py` — `list_files` / `read_file` だけを使えば local と GitHub の両方で動く

**種別を足す箇所を漏らさないため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/index/entries.py`・`index/build.py` — `ENTRY_KINDS`・`_LOADERS`・`_KIND_STRING_KEYS`・`_KIND_LIST_KEYS`
- Grep: `KIND_TOOL|ENTRY_KINDS|skills install.*hooks install.*tools install`（`tools/skill-tools/`） — 種別ごとの分岐と案内文

**契約と registry の検査を確認するため（優先度: 中）**

- 読む: `maintenance/docs/skill-tools-contract.md`「入力契約」、`maintenance/docs/repo-ssot-pattern.md`
- Grep: `repo-hooks.yaml`（`maintenance/scripts/`・`lefthook.yml`・`tools/_plugin/`） — 同じ扱いが要る場所

## 触るファイル

### 新規

- `registry/repo-templates.yaml` — `version: 1` と `root: templates/core` だけ。冒頭コメントは `repo-hooks.yaml` にならう
- `tools/skill-tools/skill_tools/templates/catalog.py` — 宣言の読み込み・検証と、配るファイル一覧（種類付き）への展開
- `tools/skill-tools/skill_tools/cli/templates_cmd.py` — `templates` グループ（このステップでは `list`）
- `tools/skill-tools/tests/test_templates_catalog.py`

### 変更

- `tools/skill-tools/skill_tools/models.py` — `TemplateRecord`
- `tools/skill-tools/skill_tools/cli/__init__.py` — グループの登録、`COMMAND_GROUPS`、トップレベルの説明
- `tools/skill-tools/skill_tools/index/entries.py`・`index/build.py`・`cli/index_cmd.py` — `template` の追加
- `tools/skill-tools/docs/index-and-search.md`・`docs/cli-reference.md`（生成物。版を上げると pre-commit が作り直す）・`README.md`・`CHANGELOG.md`・`pyproject.toml`（マイナー）
- `maintenance/docs/skill-tools-contract.md`・`maintenance/docs/repo-ssot-pattern.md`・`AGENTS.md`・`README.md` — registry の一覧と入力契約

## 決定事項・注意点／落とし穴

| 決定                                                                                       | 理由                                                                                                                                  |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------- |
| `templates` は独立したグループにする（`skills` の一種にしない）                            | 導入の単位・更新の規則・記録が違う。「名詞グループ + 動詞」の規則にも合う                                                             |
| ルート直下の互換コピー（`generate_registry_compat.py`）に `repo-templates.yaml` を足さない | あれは `registry/` を知らない旧 skill-tools 向け。旧版は `templates` を持たない                                                       |
| 宣言の検証は skill-tools 側でも行い、`check_template_versions.py` を import しない         | 別リポジトリの別配布物。skill-tools は他の source も読む。形の正本は `VERSIONING.md` に置き、両方のテストで同じ例を使う               |
| index の `schemaVersion` は上げない                                                        | 行の形は変わらず種別が増えるだけ。鮮度の検査が行の増加を検知して作り直す。旧版が新しい index を読むと「unknown kind」で作り直しを促す |

- GitHub source は blob 1 件につき API を 1 回呼び、トークンなしの上限は毎時 60 回。一覧だけで 11 件（`template.toml`）、knowledge-vault の導入では約 30 件を読む。`README.md` は `index build` のときだけ読み、上限に当たったら `GITHUB_TOKEN` を案内する。
- `templates` サブモジュールが未初期化の local clone では、検索は `template` を飛ばして警告し（フック・ツールと同じ）、`templates list` はエラーで `git submodule update --init templates` を案内する。
- glob の照合は Step 1 の `check_template_versions.py` と同じ規則にする。`VERSIONING.md` の判定例の表を両方のテストに入れる。ずれると、検査を通ったのに配られないファイルが出る。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md` の入力契約の節に、`repo-templates.yaml` と `template.toml` を足す（形の正本は `templates/core/VERSIONING.md` へのリンク）。

## 進め方

- **実行主体**: メイン。
- **TODO化**: 「カタログと `templates list`」「index への追加」「registry と規約文書」の 3 つ。
- 検証: skill-tools の既存テストを含めて通る。local source と GitHub source（テストの fake）で同じ一覧になる。実リポジトリで 11 件が出て、`index search --kind template` で plans が引ける。

## 計画との差分

- `index search --json` のテンプレートの結果に `version` と `installTo` を付けた。インデックスの行にも入るので、版を上げただけでもインデックスが作り直される（埋め込みは再利用）。
- 既定の検索結果にテンプレートが混ざるため、スキル `skill-tools-cli` と `docs/integrations/cli-tools.md` の検索の説明もこのステップで直した。導入コマンドが無い間は、テンプレートの `README.md` の手順を案内する。
- glob の判定例のうち templates 側のテストに無かったものを `core/tests/` に足した。
- 検証の結果は [progress/02-catalog-and-search.md](progress/02-catalog-and-search.md)。
