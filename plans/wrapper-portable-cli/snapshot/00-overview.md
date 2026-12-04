---
type: Plan
status: ready
---

# workflow/wrapper を他リポジトリから使える CLI にする

## 実装ステータス

- [ ] [01 名前空間パッケージにする](01-namespace-package.md)
- [ ] [02 単一の `wrapper` コマンドにする](02-single-cli.md)
- [ ] [03 設定・.env・ログの場所を作業先基準で解決する](03-config-and-log-resolution.md)
- [ ] [04 呼び出し元と文書を更新し、別リポジトリで受け入れ確認する](04-callers-docs-acceptance.md)

## 要件

- `uv tool install --editable '<AI>/workflow/wrapper[claude,codex,cursor,copilot]'` を 1 回行えば、任意のリポジトリで `wrapper <workflow> ...` として全ワークフローを起動できる（コアの SDK は extras なので、使うコアの extras を指定する。cline は別途アンブレラで `pnpm install`）
- ワークフローを足したら、配布側（インストール手順・エントリポイント）に手を入れずにサブコマンドとして使える（登録表に 1 行足すだけ）
- 設定（`config.toml`）・`.env`・ログ（`agent.jsonl`・`runs/`・各コアの home）を、作業先リポジトリ単位で持てる。何も置かなければユーザー共通の設定、さらに無ければ従来の `wrapper/config.toml` を使う
- `--commit` 時に作業先へ wrapper の状態ファイルがコミットされない。作業先の `.gitignore` を書き換えずに済む
- アンブレラの共有 venv（`uv sync && uv run pytest`）での既存テストと dogfood は従来どおり通る

対象外: Docker 隔離での実行モード（後続プランで検討）、PyPI 等への公開、非 editable インストールでの cline コアの動作。

## 実装ステップ

| # | ステップ | 依存 |
| - | -------- | ---- |
| 01 | `common`/`cores`/`workflows` を `workflow_wrapper` パッケージ配下へ移し、`sys.path` 操作をやめる | なし |
| 02 | `[project.scripts] wrapper` と、ワークフロー登録表・サブコマンド（`list`・`runs`）、`--config`／`--log-dir` の事前パース | 01 |
| 03 | 設定・`.env`・ログの既定パスの解決を `common/paths.py` に集約し、作業先の `.wrapper/` を使う | 02 |
| 04 | dogfood スキル・AGENTS.md 群・README・local-configs.yaml の更新、別リポジトリでの受け入れ確認 | 02, 03 |

## 主要な決定事項

- **パッケージ名は `workflow_wrapper`（src レイアウト）**: `workflow/wrapper/src/workflow_wrapper/{common,cores,workflows}`。dist 名 `workflow-wrapper` と揃える。src レイアウトにするのは、`wrapper/` を cwd にしたときに未インストールのコードを誤って import しないため
- **ワークフローは明示の登録表で見つける**: `cores` の `CORE_MODULES` と同じ形（名前 → `module:main`）。ディレクトリ走査より import 時の副作用が無く、テストで「`workflows/` 配下の全フォルダが登録済み」を検査できる
- **設定の解決順**: `--config` → `WRAPPER_CONFIG` → `<project_root>/.wrapper/config.toml` → `~/.config/workflow-wrapper/config.toml`（`XDG_CONFIG_HOME` 尊重）→ `<wrapper>/config.toml`。`project_root` は cwd の Git トップレベル（Git 外なら cwd）。`.env` は設定と別に、`<project_root>/.wrapper/.env` → ユーザー共通 → `<wrapper>/.env` を全部読み、先に読んだ値を優先する（既存の「設定済みの環境変数は上書きしない」挙動をそのまま使う）。API キーをプロジェクトごとに複製しなくて済む
- **ログの既定は `<project_root>/.wrapper/logs/`**: `--log-dir`／`WRAPPER_LOG_DIR` で上書き可。実行記録はどのリポジトリの実行かと結びつくので作業先に置く
- **`.wrapper/` は自分で自分を ignore する**: 作成時に `.wrapper/.gitignore`（中身 `*`）を書く。作業先の `.gitignore` を触らず、`--commit` の起動時検査（未コミット差分なし）にも引っかからない
- **cline コアは editable インストールでのみ対応**: bridge の `node_modules` はソースツリー内にあるため。非 editable では起動時のエラーで案内する

## 変更/新規ファイル一覧

すべて `workflow/wrapper/` 配下（アンブレラは pyproject.toml・pnpm-workspace.yaml・registry/local-configs.yaml のみ）。

- 移動: `common/` `cores/` `workflows/` `runs.py` → `src/workflow_wrapper/` 配下（01）
- 新規: `src/workflow_wrapper/__init__.py`、`src/workflow_wrapper/workflows/__init__.py` と各ワークフローの `__init__.py`（01）、`src/workflow_wrapper/cli.py`（02）、`src/workflow_wrapper/workflows/registry.py`（02）
- 変更: `pyproject.toml`（packages・scripts）、`src/workflow_wrapper/common/paths.py`・`config.py`・`env.py`・`cli.py`・`run.py`・`run_record.py`（03）、`cores/{claude,codex,cursor,copilot,copilot_cli,cline}/` のうち `paths` の定数を使うもの（03）
- 削除: `workflows/*/_paths.py`、各 `conftest.py` の `sys.path` 操作（01）
- アンブレラ: `pnpm-workspace.yaml`・`pnpm-lock.yaml`（cline bridge のパス。lock は `pnpm install` で再生成）、`README.md`・`README_EN.md`（bridge のパスの記述）、`registry/local-configs.yaml`（04 で確認）
- 呼び出し元: `workflow/.claude/skills/wrapper-dogfood/`（04）、`wrapper/AGENTS.md` ほか各 AGENTS.md、`workflow/README.md`、`wrapper/dogfood/README.md`（04）

## ルール更新ポイント

- `workflow/wrapper/AGENTS.md`: 構成図・「ワークフローの書き方」に「新しいワークフローは `workflows/registry.py` に登録する」を追記（02 完了時）。起動方法・設定とログの解決順の節を追加（03 完了時）
- `workflow/wrapper/workflows/AGENTS.md`: `_paths.py` の記述を削除し、相対 import と登録表の規約に置き換え（01・02）
- `workflow/docs/coding-conventions.md`: 「モデル・プロバイダは各ワークフローの `config.toml` で一元管理」の箇所に、wrapper の設定の解決順へのリンクを追記（03）
- `registry/local-configs.yaml`: `workflow/wrapper/config.toml`・`.env` のエントリのパス（移動しないなら据え置き）を確認（04）

## 進め方

- メインエージェントが 01→02→03→04 の順に進める。01 は機械的な移動と import 書き換えが大半なので、移動後のテスト修正だけをまとめて行う
- TODO の粒度は原則「やること」の箇条書き 1 項目 = 1 コミット。ただし各ステップの「進め方」にコミット単位を書いた場合はそちらを優先する（01 のように途中でテストが通らない作業はまとめる）。workflow サブモジュール内でコミットし、ステップ完了ごとにアンブレラのポインタを更新する
