# Step3 実装メモ

> [../03-python-collectors.md](../03-python-collectors.md) の実行で決めたこと・分かったこと。後続ステップに要る事実は Step5 の本文に反映済み。

## 計画との差分

- **vulture の抑制**: Step1 の設定（`ignore_names` 5 個・`ignore_decorators` 5 個）では、`templates/starter/` を外した今の対象で 95 件（tests 25 件）。残りの大半は、フレームワーク・標準ライブラリが名前で呼ぶもの（pydantic の `@field_validator`/`@model_validator` と `model_config`、`sqlite3` の `row_factory`・`isolation_level`、`http.server`/`socketserver` の属性、`yaml` の `ignore_aliases`、argparse の `_split_lines`、FastMCP の `on_message`、uvicorn の `should_exit`、ctypes の `dwSize`、モジュールの `__getattr__`/`__dir__`、`pytestmark`）。これらを `IGNORE_NAMES`・`IGNORE_DECORATORS` に足して 31 件にした。
- **whitelist**: `analysis/whitelist/pytest_fixtures.py` に、副作用のためだけに引数で受け取るフィクスチャ（`clean_hook_env`・`clean_tables`・`macos_cli`）を並べた。裸の名前だけのファイルなので、ruff 用に `# ruff: noqa: B018, F821` を付け、解析の対象からは `targets.EXCLUDE_PATTERNS` で外した。vulture の結果からも whitelist 自身の行は落とす。
- **jscpd のカテゴリ**: 計画の「意図的な複製の可能性」は、`findings.CATEGORIES` に `intentional-copy` を足して表した（ルール名も同じ）。判定は「両側が別々のスキル（`skills/plugins/<p>/skills/<s>/`）の中」。スキルは自己完結なので、共有ヘルパーはスキルごとにコピーされる。
- **jscpd の指摘の形**: 1 clone を 2 件（両側のファイルにそれぞれ 1 件、メッセージに相手の `path:start-end`）にした。Step5 で両方のファイルに根拠が付くようにするため。
- **jscpd の除外**: tests（`*/tests/*`・`test_*.py`・`*_test.py`・`conftest.py`・`*.test.*`・`*.spec.*`）、`templates/*`、`plans/references/*` を、設定ファイルへ書く前の Python 側で外した（jscpd の `ignore` glob には頼らない）。
- **grimp の import 名**: `[tool.setuptools] packages`（ドットを含むサブパッケージは除く）、hatch の `packages`（最後の要素）、それが無ければメンバー直下と `src/` の `__init__.py` を持つフォルダ（`tests` を除く）。`[build-system]` の無いメンバー（`workflow/playwright-app`）は何もインストールしないので対象外。memo は `src/memo/` に `__init__.py` の無い名前空間パッケージで、`find_spec(...).origin` が `None` になる。`submodule_search_locations` でメンバーの中にあるかを確かめる。インストールされていないパッケージは stderr に出して飛ばす。
- **grimp の結果**: skill_tools の 1 組（`install.policy`↔`source`）は消えた（Step1 のあとで `source` モジュールが無くなった）。memo の 13 組は Step1 と同じ。

## 実測（2026-12-17、WSL2）

- `just analyze` 全体: 約 14 秒（uv の起動を含む）。対象は Python 1,036・TS/JS 254 本。
- imports（grimp）: 13 件、1.9 秒。すべて memo の `infra.database`↔`migrations.*`。
- jscpd 5.4.3（min-tokens 100）: 172 clones → 344 件、3.4 秒。`intentional-copy` 244 件（122 clones）、`duplication` 100 件（50 clones。tools 58・agent-compat 22・skills 8・workflow 8・infra 2・mcps 2）。
- lizard: 全 11,652 関数、認知的複雑度 15 超が 363 件（py 332・ts 22・js 4・mjs 4・tsx 1）、5.4 秒。最大は `agent-logs/adapters/cline.py` の `iter_sessions` 77。
- vulture: 31 件、4.3 秒。

## 完了時の検証

- `uv run pytest tests`（maintenance/scripts）: 167 passed, 1 skipped。うち Step3 のテスト 12 本（`test_analysis_collectors_{lizard,vulture,jscpd,imports}.py`）はツールの出力をフィクスチャで与えるので、`analysis` group が無い CI でも動く。
- `uv run ruff check`／`ruff format --check`、解析用プロファイル（`analysis/ruff-analysis.toml`）での自己検査: 指摘なし。
- `just analyze` と `just analyze --only imports` を実行し、各 collector の JSON を目で確かめた。
