# 内部ツール

- レポジトリ管理等に使われる、便利ツール群
- 同階層の `justfile` から起動できるようにしておく
- lefthookにも紐づけることで、コミット時に自動実行されるようにする

## フォルダ構成（責務ごと）

- `skill/` — `SKILL.md`そのもの（frontmatterの`meta:`ブロック）を扱うスクリプト。マーケットプレイス登録の有無に関わらずリポジトリ全体を走査する（pre-commit から呼ばれたときはコミット元でステージ済みの`SKILL.md`だけ）
  - `set/` — フィールドを補完・変更する（`set_skill_versions.py`, `set_skill_descriptions.py`, `bump_skill_versions.py`, `skill_meta_field_fill.py`）
  - `check/` — lefthook等から呼ばれる検査のみのスクリプト（`check_skill_version_bump.py`, `check_skill_repo_tools.py`, `check_repo_tool_relations.py`）。env検査はここに混ぜない
  - `query/` — 関係グラフなど、書き換えない列挙・照会（`list_skill_tool_impact.py`、`rank_skill_risk.py`）。justレシピのみ。lefthookには繋がない
  - `util/` — 上記が共有するヘルパー（frontmatter読み書き、`meta_field.yaml`ローダ、`repo-tools.yaml`ローダ、workspace 依存読み取り、スキル↔ツールグラフ等）。新規消費者は`set/`・`check/`・`query/`に限る
- `check/` — SKILL.md以外の検査（`check_tool_env_loading.py`：`find_dotenv` / `usecwd=True` / パス無し`load_dotenv()`はjustレシピのみでlefthookに繋がない。`scan_staged_secrets.py`はlefthookのsecretlintジョブから呼ばれ、Windowsのargv長制限を避けるためにgitのステージ済み一覧を分割して渡す。`check_local_configs.py`は`registry/local-configs.yaml`を読み、全リポジトリの index に対してローカル設定ファイルの追跡・gitignore・example を検査する。`precommit check`の task としてlefthookとCIから呼ばれる。justレシピ`local-configs-check`。`check_skill_tools_help.py`はステージ済みの`tools/skill-tools/docs/cli-reference.md`先頭の版が`pyproject.toml`と一致するかを見る（`precommit check`の task）。`run_workspace_tests.py`は uv workspace の各メンバーと`maintenance/scripts`で`uv run pytest`を 1 つずつ実行する（まとめて 1 回だと同名の`conftest.py`が衝突する）。CIの`umbrella-check.yml`の`workspace-tests`ジョブとjustレシピ`workspace-test`から呼ばれ、lefthookには繋がない）
- `plugin_meta/` — `ai-tools.yaml`（SSOT）を起点に、プラグイン・マーケットプレイス・スキルカタログなどの集約メタ情報を生成するスクリプト
  - `generate/` — `marketplace.json`/`skill-catalog.json`/`CATALOG.md`/Cline rules/Copilot instructions/Cursor rules/READMEセクションなどを再生成する（すべて`generate_*.py`、丸ごと再生成でマージではない）
  - `util/` — `ai-tools.yaml`ローダ（`ai_tools_config.py`）
- `okf_docs/` — `maintenance/docs/*.md`のfrontmatter `description`から`maintenance/docs/index.md`の一覧（BEGIN/ENDマーカーの間）を再生成する（`generate_maintenance_docs_index.py`、`--check`で差分検出のみ）。precommitの`fix`タスク
- `release/` — `repo-tools.yaml`の登録ツールについて、対象フォルダ配下の変更検知に応じて各マニフェスト版数を自動で上げる（Pythonは`pyproject.toml`、Nodeは`package.json`。`bump_tool_versions.py`）。`build_skill_tools_help.py`は、skill-toolsの版がコミットで変わるときに`tools/skill-tools/docs/cli-reference.md`（全`--help`の生成物）を作り直してステージする（precommitの`fix`タスク`skill-tools-help-doc`、preflightで未ステージ変更・一時インデックスを拒否。フック外・`--all`では無条件に再生成しステージしない。justレシピ`skill-tools-help-doc`）。`release: true`は引き続き`.github/workflows/tool-release.yml`のタグ+Release対象だけを表す。`repo-tools.yaml`は`skill/util/repo_tools_registry.py`を経由せず直接読む（同util の新規消費者を`skill/set`・`skill/check`・`skill/query`以外に増やさない方針のため。詳細は[repo-tools-config](../docs/repo-tools-config.md)参照）
- `precommit/` — lefthookの`pre-commit`から呼ばれる単一エントリ（`python -m precommit preflight|fix|check`、justレシピ`precommit-preflight`/`precommit-fix`/`precommit-check`）。フックではjustが渡す`--origin`のリポジトリ（コミット元）だけを読み書きし、アンブレラの集約生成（`umbrella_only`）はアンブレラのコミットでだけ走る。上記`skill/`・`plugin_meta/`・`release/`の各`main()`をプロセス内で依存順に実行し、タスクごとのglobはステージ済みパスに対してここで判定する。lefthookジョブを1本ずつ増やすとジョブごとに`powershell`+`uv run`の起動コスト（約1秒）がかかるため、新しいPythonタスクは`precommit/__main__.py`の`FIX_TASKS`/`CHECK_TASKS`へ足し、lefthook側は該当ジョブの`glob`に追加するだけにする
- `links/` — `.links.yaml`で宣言したJunctionの作成・検査・除去（`python -m links sync|check|clean|post-checkout`、justレシピ`links-*`。lefthookの`post-checkout`は警告だけ）。`links/fs.py`の`is_link_like`/`walk_no_links`は、maintenance/scripts内でリポジトリを走査するコードが共通で使う（Junctionは`is_symlink()`がFalseで`os.walk`が辿るため）。仕様は[repo-layout](../docs/repo-layout.md)
- `branches/` — アンブレラと全サブモジュールで同じ名前のブランチをまとめて扱う（`python -m branches status|list|work|new|switch|delete|push|pull`、justレシピ`branch-*`）。端末・worktree ごとの作業ブランチ名はアンブレラの worktree 単位の git config `umbrella.workBranch`（`work` で設定。`new`/`switch` の既定名、`status` の照合に使う）。状態を変えるコマンドは全リポジトリを先に検査し、1 つでも引っかかれば何も変えない。push はサブモジュール→アンブレラ、pull はアンブレラ→サブモジュールの順。サブモジュールの列挙は`repo_git.submodule_paths`を使う。手動実行のみでlefthookには繋がない
- `reorg/` — リポジトリ再編（`git mv`）後のパス参照の一括書き換え（`rewrite_moved_paths.py`。移動表は`reorg/tables/*.json`）と、相対Markdownリンクの切れ検出（`check_links.py`）。手動実行のみ
- `analysis/` — リファクタ候補を探す静的解析（`python -m analysis [--only NAME] [--out DIR]`、justレシピ`static-analysis`、ルートの`just analyze`）。書き換えない照会で、justレシピのみ。lefthook・CIには繋がない。対象は`repo_git.tracked_files`（全リポジトリの index）から`targets.py`の拡張子と除外パターン（生成物・意図的な複製）で選び、ファイルシステムは走査しない。ツールごとの collector（`collectors/`）が共通の指摘形式（`findings.py`）を返し、gitignore 済みの`temp/static-analysis/collectors/<name>.json`に書く。ruff は`ruff-analysis.toml`（ルートの`pyproject.toml`を`extend`）を`--config`で渡すので、普段の`ruff check`・pre-commit には効かない。解析ツールはルートの`pyproject.toml`の`analysis` dependency group（`uv run --frozen --group analysis`）。テストは CI が`dev` group しか入れないので、ruff 以外のツールの出力はフィクスチャで与える。計画は`plans/static-analysis/`
- 各スクリプトは`maintenance/scripts`をcwdとして`python -m <package>.<module>`で実行する想定（`justfile`のレシピ、または`uv run --directory maintenance/scripts python -m ...`）。`generate/`配下のスクリプトは`skill/util/`のヘルパーも参照することがある（例: カタログ生成がSKILL.mdのfrontmatterを読む）
