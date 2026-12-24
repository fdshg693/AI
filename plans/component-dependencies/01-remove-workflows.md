---
type: Plan Step
---

# Step 1: `repo-workflows.yaml` と `workflows` コマンドを廃止する

## やること

カタログ・コマンド・フィードバックの種別 `workflow`・生成コピー・文書の記述を消す。載っている 2 件（`microsoft-official-research`・`multi-source-web-research`）の内容は、`ms-learn`・`tav-cli` スキルとその `digest.md` にあるので移さない。消す前に、`handoff` と `when` の内容がスキル側にあることだけ確かめる。

先に、skill-tools が `template.toml` の知らないキーを警告して無視するようにする。今は 1 件でも知らないキーがあると `templates` の全コマンドが止まる（`templates/catalog.py` の `_check_declaration`）。template-distribution の公開より前に入れておけば、Step 5 でキーを足しても公開版は止まらない。

## 読むべきファイル・実行推奨Grep

**消し漏れを防ぐため（優先度: 高）**

- Grep: `repo-workflows|repo_workflows|workflows_cmd|WORKFLOWS_FILENAME|list_workflow_ids|skill-tools workflows`（アンブレラと各サブモジュール。ripgrep はサブモジュールごとに実行する）
- 読む: `tools/skill-tools/skill_tools/workflows/__init__.py` — `skill_requirements` と `_csv_metadata` は残す。`cli/doctor_cmd.py` が使っている

**種別 `workflow` の分岐を確かめるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/feedback/__init__.py`・`feedback/records.py`・`cli/feedback_cmd.py`

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/needs/__init__.py` — `skill_requirements` の移し先。Step 3 で広げる

### 変更

- `tools/skill-tools/skill_tools/templates/catalog.py`・`tests/test_templates_catalog.py` — 知らないキーの扱い
- `tools/skill-tools/skill_tools/cli/__init__.py`・`cli/doctor_cmd.py`・`cli/feedback_cmd.py`・`feedback/{__init__,records}.py`
- `tools/skill-tools/tests/test_fb.py`・`test_fb_records.py`、`README.md`・`docs/index-and-search.md`・`CHANGELOG.md`・`pyproject.toml`（マイナー）。`docs/cli-reference.md` は版を上げると pre-commit が作り直す
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md`
- `maintenance/scripts/plugin_meta/generate/generate_registry_compat.py`・`precommit/__main__.py`・`tests/test_precommit_boundary.py`、`lefthook.yml`
- `AGENTS.md`・`README.md`・`README_EN.md`、`maintenance/docs/` の `skill-tools-contract.md`・`repo-ssot-pattern.md`・`repo-layout.md`・`tool-companion-skills.md`・`hook-distribution.md`（`index.md` は生成物）

### 削除

- `registry/repo-workflows.yaml`・`repo-workflows.yaml`
- `tools/skill-tools/skill_tools/workflows/`・`cli/workflows_cmd.py`・`tests/test_workflows.py`・`tests/test_cli_workflows.py`

## 決定事項・注意点／落とし穴

- `template.toml` の誤字は、templates 側の `check_template_versions.py` が今までどおりエラーにする。`schema` が `1` 以外のときのエラーも変えない。
- `workflows` に猶予期間は置かない。古い skill-tools で影響を受けるのは `workflows` だけで、`feedback add` はファイルが無ければ 0 件として扱う。
- 収集 API（`infra/skill-tools-telemetry/lambda/handler.py`）の種別 `workflow` は**残す**。古い版の利用者が送ってくるため。
- フィードバック置き場の `workflows/` に過去の記録がある端末では、`feedback list` に出なくなる。消しはしないことを CHANGELOG に書く（この端末の `tools/skill-tools/fb/` には無い）。
- `test_precommit_boundary.py` は `repo-workflows.yaml` を題材に使っている。`repo-hooks.yaml` などに置き換え、検査の内容は変えない。
- `docs/log.md` と `maintenance/scripts/reorg/tables/` は過去の記録なので直さない。
- `workflow/` サブモジュールと GitHub Actions の workflow は別物。一括置換しない。

## ルール更新ポイント

- 上の「変更」にある `AGENTS.md`・`README.md`・`maintenance/docs/` の記述。

## 作業単位

- [x] `tools`: `template.toml` の知らないキーを無視する
- [x] `tools`: `skill_requirements` を移し、コマンドと種別を消す（テスト・docs・スキルを含む）
- [x] アンブレラ: カタログ・生成コピー・フック設定・文書を消し、`tools` のポインタを更新する

## 進め方

- **実行主体**: メイン。
- 検証: `uv run pytest tools/skill-tools/tests` と `maintenance/scripts/tests`。`skill-tools --help` に `workflows` が無い。上の Grep に残るのは、過去の記録と CHANGELOG だけ。
