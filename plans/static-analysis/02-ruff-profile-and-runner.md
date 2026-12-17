---
type: Plan Step
status: implementing-done
---

# Step 2: 解析用 ruff プロファイルと `analysis` パッケージの骨格

> [00-overview.md](00-overview.md) の続き。

## やること

1. 普段の ruff 設定を `extend` する解析専用の設定ファイルを作り、複雑度・設計の臭い系のルールを有効にする。
2. `maintenance/scripts/analysis/` を作り、(a) 対象ファイルの列挙、(b) collector が返す共通の指摘形式、(c) ruff の collector、(d) 結果を `temp/static-analysis/` に JSON で書く入口（`python -m analysis`）を実装する。
3. `maintenance/scripts/justfile` に `static-analysis`、ルートの `justfile` に `analyze` を足す。

## 読むべきファイル・実行推奨Grep

**既存の ruff 設定と、変えてはいけない範囲を確かめるため（優先度: 高）**

- 読む: `pyproject.toml` の `[tool.ruff]`・`[tool.ruff.lint]`・`[dependency-groups]`
- 読む: `justfile` の `py-lint`、`lefthook.yml` と `maintenance/lefthook/submodule.yml` の ruff ジョブ — 解析用設定がこれらに効かないこと

**同じ型の既存スクリプトを手本にするため（優先度: 高）**

- 読む: `maintenance/scripts/skill/query/rank_skill_risk.py` — 書き換えない照会・順位付けの前例
- 読む: `maintenance/scripts/repo_git.py`（`submodule_paths` など） — リポジトリ・サブモジュールの列挙
- 読む: `maintenance/scripts/links/fs.py` の `walk_no_links` — Junction を辿らない走査の約束（今回は `git ls-files` を使うが、同じ約束を守る）
- 読む: `maintenance/scripts/AGENTS.md` — パッケージの置き方、`python -m` での起動

**除外すべき生成物を洗い出すため（優先度: 中）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/` — ツールごとに複製された追跡済みの `.py` 34 本・`kilo/*.ts` 5 本。必ず除外する
- Grep: `.agent-compat-copy`、`registry/local-configs.yaml`、`.gitignore` の生成物 — 他に追跡されている生成物（`gaw-issue-triage.lock.yml` など）を除外リストに入れるか判断する
- 判断: `templates/`（C901 が 25 件）・`plans/references/`・`templates/starter/` を除外するか、別カテゴリにするか
- 除外に足す（Step1 で判明）: `.claude/workflows/*.js`（Workflow スクリプト。トップレベル `return` を含み、TS/JS のパーサが構文エラーにする）、`plans/*/rough/`（実験スクリプト。未使用コード検出が名前で呼ぶ関数を全部拾う）

## 触るファイル

- 新規: `maintenance/scripts/analysis/ruff-analysis.toml` — `extend` で root `pyproject.toml` を読み、解析用ルールを足す
- 新規: `maintenance/scripts/analysis/__init__.py`
- 新規: `maintenance/scripts/analysis/__main__.py` — 入口（collector の選択、出力先）
- 新規: `maintenance/scripts/analysis/targets.py` — `git ls-files -z --recurse-submodules` による対象の列挙と、接頭辞一覧による除外。Python と TS/JS（`.ts`・`.tsx`・`.js`・`.mjs`・`.cjs`・`.astro`）の一覧を分けて返し、外部ツールに渡す一覧ファイル（`temp/static-analysis/targets-*.txt`）も書く
- 新規: `maintenance/scripts/analysis/findings.py` — 共通の指摘形式
- 新規: `maintenance/scripts/analysis/collectors/ruff.py`
- 新規: `maintenance/scripts/tests/test_analysis_targets.py`、`test_analysis_ruff.py`
- 変更: `pyproject.toml` — `analysis` dependency group（`lizard`・`vulture`・`grimp`。ruff は `dev` にある）。ここではまだ group を空にせず、Step3 で使う 3 本をまとめて入れてよい。`uv.lock` も同じコミットで更新
- 変更: `maintenance/scripts/justfile`（`static-analysis`）、`justfile`（`analyze` → `just --justfile maintenance/scripts/justfile static-analysis`）
- 変更: `maintenance/scripts/AGENTS.md` — フォルダ構成に `analysis/`

## 決定事項・注意点／落とし穴

- 解析用ルール（Step1 で確定）: `extend-select = ["C90", "PLR0911", "PLR0912", "PLR0913", "PLR0915", "B", "SIM", "PERF"]`、`mccabe.max-complexity = 10`、preview は使わない。`UP`・`ARG`・`FURB`・`PLW`・`ERA` は件数のわりにリファクタの判断に効かないので入れない（UP017 210 件、ARG005 161 件など。[progress](progress/01-research-results.md)）。`RUF001`〜`RUF003` も入れない。C901 は生成物を除いて 198 件の見込み
- ruff の設定解決（0.16.2 で確認済み）: `--config <file>` を渡すとその設定が全ファイルに使われ、近くの `pyproject.toml` は読まれない。`--config` と `--isolated` は併用できない。サブモジュールに ruff 設定は無い
- `extend` は設定ファイルからの相対で解かれるが、`exclude` などの相対パスは CWD からの相対になる。ルールは `select` ではなく `extend-select` で足す（`select` は既存の選択を置き換える）
- ファイル一覧を明示して渡すと、`force-exclude = true` が無い限り `exclude` は効かない。除外は `targets.py` の一覧で行い、ruff の `exclude` には頼らない
- ファイル一覧を ruff に渡すとき、Windows の argv 長制限に当たる。`check/scan_staged_secrets.py` と同じく分割して渡す。ディレクトリ単位で渡して ruff の走査に任せる方法は、Junction を辿らない保証を gitignore に頼ることになるので採らない
- `git ls-files` は `-z` で読む（`core.quotePath` が非 ASCII のパスをエスケープするため）。index ベースなので、未追跡の新規ファイルは対象外になり、作業ツリーで消したファイルは一覧に残る（存在しないファイルは飛ばす）。これは Step6 の文書に書く
- テスト: CI の workspace-tests は `dev` group しか入れないので、ruff 以外のツールを前提にしない。ツールの出力をフィクスチャで与えてパーサを試す（ruff は `dev` にあるので実物でもよい）
- サブモジュールが未初期化（deinit）でも落ちないこと。`git ls-files --recurse-submodules` は未初期化のサブモジュールを黙って飛ばすので、レポートに「解析しなかったリポジトリ」として出す
- `uv run --group analysis` を使い、`--frozen` を付けて `uv.lock` を書き換えない（precommit-followups の Step2 と同じ方針）。普段の `uv sync` は余計なパッケージを消すので、その後の初回の `just analyze` はツールの入れ直しで遅くなる（性能上の注意として Step6 の文書に書く）
- ルートの `pyproject.toml` を変えるコミットは、precommit-followups の Step2 が入っていれば `uv-lock` ジョブの対象になる（[00-overview.md](00-overview.md) の進め方を参照）
- 出力の JSON は Step5 が読む中間形式。パスはアンブレラのルートからの相対・`/` 区切りに揃える

## ルール更新ポイント

- `maintenance/scripts/AGENTS.md`（本ステップ）: `analysis/` の責務。just レシピのみで lefthook・CI には繋がないこと

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) ruff 設定と件数の確認、(2) 対象列挙と指摘形式、(3) ruff collector と入口・just レシピ、の 3 項目。各項目でテストを足してからコミットする。

## 実行中に判明した変更

- 2026-12-17（Step2 完了）: `templates/starter/` は `templates/core/*/references` の導入済みコピーなので除外し、`templates/core/` は残した（`plans/references/` に Python は無い）。出力は collector ごとの `collectors/<name>.json` と `targets.json` に分け、`--only` で一部だけ再実行しても他の結果が残るようにした。PLR09xx はメッセージに関数名が無いので、指摘位置の識別子を読んで `symbol` を埋めた。全体で Python 1,028・TS/JS 254 本、ruff 799 件（C901 192）、0.5 秒。詳細は [progress/02-implementation-notes.md](progress/02-implementation-notes.md)。
- 2026-12-17（Step1）: 解析用ルールを確定し、`analysis` group の中身（lizard・vulture・grimp）、除外の追加（`.claude/workflows/*.js`・`plans/*/rough/`）、TS/JS の一覧の書き出しを足した。
