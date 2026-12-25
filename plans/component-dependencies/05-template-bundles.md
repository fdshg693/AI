---
type: Plan Step
---

# Step 5: テンプレートに部品を同梱する

## やること

`template.toml` に `[bundle]` を足す。`skills`・`hooks`・`tools` の配列を持ち、どれも省略できる。`templates install <name>` は、テンプレート（`includes` の子を含む）と、同梱のスキル・フック・それらの必須を入れる。ツールは導入コマンドを案内する。

- 導入済みのテンプレートで同梱が欠けているときは、`templates install` の再実行で欠けたものだけを入れる。clone した別の端末でも、これでそろう。
- `status` は不足を `bundle-missing` として示すが、要対応には数えない。`skills sync`・`hooks sync` は、同梱の部品を消さない。
- `templates list --json` と検索結果に同梱を載せる。

## 読むべきファイル・実行推奨Grep

**宣言の検証を 2 か所でそろえるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/templates/catalog.py`、`templates/core/check_template_versions.py`（`KNOWN_KEYS`・`value_problems`）、`templates/core/VERSIONING.md`

**導入の流れに組み込むため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/templates_cmd.py`、`templates/install.py`（`install`・`apply_template_changes`）
- 読む: `tools/skill-tools/skill_tools/cli/lock_cmd.py`（`MUTATING_COMMANDS`）・`cli/__init__.py`（`_PLAIN_COMMANDS`）— `templates` は `skill-tools.lock` の自動更新を通らない

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/templates/{catalog,install}.py`・`models.py`・`needs/`・`index/entries.py`・`cli/{__init__,templates_cmd,lock_cmd,skills_sync,hooks,status_cmd}.py`
- `tools/skill-tools/tests/` — `test_templates_catalog.py`・`test_templates_install.py`・`test_skills_sync.py`・`test_hooks_sync.py`・`test_status_cmd.py`・`test_lockfile.py`・`test_index_entries.py`
- `tools/skill-tools/` の `README.md`・`docs/{templates,needs,index-and-search}.md`・`CHANGELOG.md`・`pyproject.toml`、スキル `skill-tools-cli`
- `templates/core/` の `VERSIONING.md`・`AGENTS.md`・`check_template_versions.py`・`tests/test_check_template_versions.py`、スキル `template-create`・`template-review`
- `maintenance/scripts/skill/check/check_needs.py` とテスト、`maintenance/docs/skill-tools-contract.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                              | 理由                                                                         |
| ------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 同梱に「必須」と「推奨」の区別は作らない                                                          | テンプレートの本文は同梱が無くても回るように書くので、すべて同じ扱いで足りる |
| 書き込みは スキル → フック → テンプレート の順。計算と検査は全部先に終える                        | 途中で止まっても、再実行で残りが入る                                         |
| テンプレートのファイルに衝突があっても、同梱は入れる。終了コードは今までどおり `4`                | 衝突は後から片付けるもので、同梱とは関係が無い                               |
| 名前が実在するかは、アンブレラの `check_needs.py` で検査する                                      | templates リポジトリだけでは、スキルやフックの一覧が分からない               |
| 本文でスキルに触れるときは「`<名前>` スキルが入っていれば使う。無ければこの節の手順で行う」と書く | 名前だけを書くと、入っていない環境で手順が切れる                             |
| 導入先の `skill-tools.yaml` は書き換えない                                                        | 利用者が管理するファイルのため                                               |

- `sync` と `status` は、導入済みのテンプレート名を `skill-tools.templates.lock` から、同梱を source から求める。**source のカタログが読めないときは、`sync` は何も消さずに止まる。**
- `templates remove` は、同梱で入れた部品を残し、残ることを 1 行で知らせる。
- `[bundle]` を変えたら、既存の規則どおりテンプレートの版を上げる（追加は minor）。
- 検索結果に出るのは、利用者が `index build` をし直してから。docs に書く。
- [template-distribution](../template-distribution/06-feedback-and-telemetry.md) のデプロイは済んだので、`templates` の書き込みコマンドに `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける必要はもう無い。

## ルール更新ポイント

- `templates/core/VERSIONING.md` に項目と版の上げ方、`core/AGENTS.md` に本文の書き方、`skill-tools-contract.md` に名前を検査する場所を足す。

## 作業単位

- [x] `tools`: 宣言の読み取りと、一覧・検索への表示
- [x] `tools`: `sync` の保護と `status`
- [x] `tools`: `templates install`・`update`・`remove` と lock の更新
- [x] `templates`: 宣言の検査と規則
- [x] アンブレラ: 名前の検査・契約の文書・ポインタの更新

## 進め方

- **実行主体**: メイン。
- 検証: スキルとフックを同梱したテスト用テンプレートで、`--dry-run`・`--no-deps`・衝突あり・`includes` の子の同梱・再実行・`lockfile: true` を確かめる。

## 計画との差分

- テンプレートを「同梱の部品を必要とするスキル」とみなして、Step 3・4 の仕組みに載せた（`needs/bundle.py`）。CLI 側は `cli/templates_bundle.py`（導入）と `cli/bundle_notice.py`（保護と案内）。
- `templates install` に `--agent` も足した。無いと、フックを Claude 以外に登録できないため。
- `sync` がテンプレートの一覧を読むのは、消すものがあるときだけ。読めない source でも、消すものが無ければ動く。source は読めるがそのテンプレートが無いときは、止まらずに警告して保護を外す（廃止されたテンプレートで `sync` が使えなくなるのを防ぐため）。
- `skills sync --locked` は、lock にある同梱のスキルを入れる。入れないと、clone した端末で必ず lock と合わずに止まるため。
- `hooks sync` は、同梱のフックをどのエージェント向けに入れたものでも残す。
- `templates remove` は source を読まないので、残る部品の名前は出さず、スキルかフックが入っていれば 1 行で知らせる。
- `status --offline` は同梱を調べない（同梱の一覧が source にしか無いため）。
- `check_needs.py` は pre-commit で `template.toml` と `templates` のポインタの変更でも走るようにした（`maintenance/scripts/precommit/__main__.py`）。
- 実際のテンプレートにはまだ `[bundle]` を書いていない（Step 6）。テストは `tests/test_templates_bundle.py` にまとめた。
