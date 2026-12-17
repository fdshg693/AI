---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-tools.md](01-research-tools.md) — 解析ツールの選定（Python・TS/JS・churn）と、このリポジトリでの実測
- [x] [02-ruff-profile-and-runner.md](02-ruff-profile-and-runner.md) — 解析用 ruff プロファイルと `analysis` パッケージの骨格（対象列挙・共通の指摘形式）
- [x] [03-python-collectors.md](03-python-collectors.md) — Python の追加解析（未使用コード・重複・import 依存）を collector として足す
- [x] [04-ts-collectors.md](04-ts-collectors.md) — TS/JS パッケージの解析を collector として足す
- [x] [05-hotspot-report.md](05-hotspot-report.md) — churn と合わせたホットスポット順位付けと Markdown レポート
- [x] [06-docs-and-skill.md](06-docs-and-skill.md) — 規約文書・メンテ用スキル・索引の更新

# 静的解析によるリファクタ候補の可視化 実装プラン - 概要

## 要件

- アンブレラとサブモジュール全体（Python 主体、TS/JS 一部）に静的解析をかけ、リファクタすべき箇所（複雑すぎる関数、未使用コード、重複、依存の絡まり）を一覧にできるようにする。
- 結果は「よく変更される × 複雑」なホットスポットの順に並べ、どこから手を付けるかを決められる形の Markdown レポートにする。
- コマンド 1 つ（`just analyze`）で手元から再実行でき、エージェントもレポートを読んでリファクタに着手できる。
- 既存のコミット・CI の流れ（lefthook、`umbrella-check.yml`）は止めない。最初はレポートを出すだけで、ゲートにはしない。

## 実装ステップ

1. [01-research-tools.md](01-research-tools.md) — 候補ツールを比較し、採用ツールと設定方針を決める。Web 調査と実測
2. [02-ruff-profile-and-runner.md](02-ruff-profile-and-runner.md) — 解析専用の ruff 設定、対象ファイルの列挙、collector 共通の指摘形式、`just analyze` の入口
3. [03-python-collectors.md](03-python-collectors.md) — 関数単位の複雑度（lizard）・未使用コード（vulture）・重複（jscpd）・import 循環（grimp）の collector。lizard と jscpd は TS/JS も扱う
4. [04-ts-collectors.md](04-ts-collectors.md) — TS/JS の未使用ファイル・export・依存（knip）の collector
5. [05-hotspot-report.md](05-hotspot-report.md) — リポジトリごとの git churn と指摘を合わせたスコアリングとレポート出力
6. [06-docs-and-skill.md](06-docs-and-skill.md) — `maintenance/docs/` の概念ドキュメント、`maintenance/plugin` のスキル、索引の更新

Step3 と Step4 は互いに独立していて、どちらも Step2 の後に進められる。Step5 は Step3・4 の collector がそろってから着手する（collector が欠けていても動くように作るので、Step4 を後回しにして Step5 を先に進めてもよい）。

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                 | 理由                                                                                                                                                                                                       |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 最初はレポート専用にし、lefthook・CI のゲートにしない                                                                                                                                                                                                | 既存コードで数百件規模の指摘が出る（C901 だけで 241 件）。いきなりゲートにするとコミットが止まる。ゲート化（ratchet）は結果を見てから別プランで決める                                                      |
| 普段の `[tool.ruff.lint]`（フォーマッタ寄りの緩いルール）は変えず、解析用の ruff 設定を別ファイルにして `extend` する                                                                                                                                | pre-commit と `just py-lint` の結果を変えないため                                                                                                                                                          |
| 実装は `maintenance/scripts/analysis/` に置く                                                                                                                                                                                                        | このリポジトリの保守にしか意味がない処理なので、[repo-layout](../../maintenance/docs/repo-layout.md) の判定で「リポジトリ都合」に当たる。`skill/query/rank_skill_risk.py` と同じ「書き換えない照会」の扱い |
| 対象ファイルはファイルシステムを走査せず、`git ls-files --recurse-submodules` で列挙する                                                                                                                                                             | Junction（`.links.yaml`）、`node_modules`、gitignore 済みの生成コピー（`.cline/skills/` 等）を自然に外せる。リポジトリを走査するコードは Junction を辿らないという規約に合う                               |
| 出力は gitignore 済みの `temp/static-analysis/` に書き、コミットしない                                                                                                                                                                               | 実行のたびに変わる生成物で、レビュー対象ではない                                                                                                                                                           |
| 採用ツール: ruff（ルール指摘）・lizard（Python・TS の関数単位の複雑度）・vulture（未使用）・jscpd（重複）・grimp（import 循環）・knip（TS の未使用）。型検査は入れない                                                                               | Step1 の実測で全部合わせて 30 秒以内。ty は 1,581 件で注釈の未整備しか示さない。比較は [01-research-tools.md](01-research-tools.md)                                                                        |
| Node 製のツール（jscpd・knip）は root `package.json` の devDependencies で版を固定する                                                                                                                                                               | `pnpm dlx` だと版が lock に残らず、pnpm 11 が `pnpm-workspace.yaml` に書き込もうとすることがある                                                                                                           |
| 外部ツールにはファイル一覧を argv で並べず、一覧ファイル・設定ファイル・Python API で渡す                                                                                                                                                            | Windows のコマンドライン上限（約 32K 文字）を Python＋TS の一覧（82KB）が超える。vulture は分割するとファイルをまたいだ使用を数えられない                                                                  |
| 解析用の Python ツールは root `pyproject.toml` の専用 dependency group（`analysis`）に入れる                                                                                                                                                         | 普段の `uv sync`（`dev` だけ）を重くしない。版を `uv.lock` で固定できる                                                                                                                                    |
| 各 collector は共通の指摘形式（ツール・ルール・パス・行・シンボル・数値・カテゴリ）を返す                                                                                                                                                            | Step5 で複数ツールの結果を 1 つの順位にまとめるため                                                                                                                                                        |
| 追跡されている生成物・意図的な複製は、パスのパターン一覧（`analysis/targets.py` の `EXCLUDE_PATTERNS`）で除外する（`agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/`・`.claude/workflows/`・`plans/*/rough/`・`templates/starter/`） | 生成された複製が C901 の 241 件中 43 件を占め、重複検出も埋めてしまう                                                                                                                                      |
| collector のテストは、ツールの出力をフィクスチャで与えて解析部分だけを試す                                                                                                                                                                           | CI（`umbrella-check.yml` の workspace-tests）は `dev` group しか入れないので、`analysis` group のツールを前提にしたテストは落ちる                                                                          |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `maintenance/scripts/analysis/`（`__init__.py`、`__main__.py`、対象列挙、指摘形式、collector 群、スコアリング、レポート）
- `maintenance/scripts/analysis/whitelist/`（vulture の誤検知の抑制）、`maintenance/scripts/analysis/ts-config/knip.json`・`knip-package.json`
- `maintenance/scripts/analysis/ruff-analysis.toml`
- `maintenance/scripts/tests/test_analysis_*.py`
- `maintenance/docs/static-analysis.md`
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`（名前は Step6 で確定）

### 変更

- `pyproject.toml`（`analysis` dependency group）、`uv.lock`
- `package.json`・`pnpm-lock.yaml`（jscpd は Step3、knip は Step4 で devDependencies に追加）
- `justfile`（`analyze`）、`maintenance/scripts/justfile`（`static-analysis`）
- `maintenance/scripts/AGENTS.md`（フォルダ構成に `analysis/` を追記）
- `maintenance/docs/index.md`（生成。`okf_docs` が再生成する）
- `maintenance/plugin/skills/exploring-this-repo/SKILL.md`、`maintenance/plugin/skills/meta/SKILL.md`（ルーティング）、`maintenance/plugin/README.md`
- （Step6 の判断次第）各サブモジュールの `.links.yaml`

## ルール更新ポイント

- `maintenance/scripts/AGENTS.md`（Step2）: `analysis/` の責務（書き換えない照会、just レシピのみ、lefthook には繋がない）
- `maintenance/docs/static-analysis.md`（Step6, 新規・OKF frontmatter 付き）: 採用ツールと役割分担、スコアの意味、除外の決め方、ゲートにしていない理由
- `AGENTS.md`（Step6）: 「テクニック」節に、リファクタ対象を探すときは `just analyze` のレポートから始める旨を 1 行（入れるかは Step6 で判断。入れすぎを避けるため、スキルへのルーティングで足りるなら入れない）

## 進め方

- **TODO化**: ステップ一覧の各項目をそのまま 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- 着手前に [precommit-followups](../precommit-followups/00-overview.md) の Step2（`uv.lock` の扱い）の状態を確認する。両プランとも `pyproject.toml`・`uv.lock`・`maintenance/scripts/justfile`・`maintenance/scripts/AGENTS.md` を触る。`depends_on` は宣言しない（どちらが先でも成り立ち、着手条件ではないため。衝突を避けたいだけ）。followups の Step2 が先に入っていれば、ルートの `pyproject.toml` をステージしたコミットで `uv-lock` ジョブとサブモジュールの鮮度検査が走る前提で Step2 をコミットする。

## 実行中に判明した変更

- 2026-12-17（Step6 完了）: スキル名を `finding-refactor-targets` に確定。サブモジュールの `.links.yaml` と `AGENTS.md` は変えない（`meta` からのルーティングで足りる）。詳細は [progress/06-implementation-notes.md](progress/06-implementation-notes.md)。
- 2026-12-17（Step5 完了）: churn 集計・スコアリング・レポート出力を足した（`analysis/churn.py`・`score.py`・`report.py`）。`just analyze` 1 回で collector からレポートまで約 28 秒。Step6 に CLI 引数とレポート構成を書く旨を反映した。詳細は [progress/05-implementation-notes.md](progress/05-implementation-notes.md)。
- 2026-12-17（Step4 完了）: knip の collector を足した。knip は 6.56.0 に固定（最新版は pnpm の minimumReleaseAge に掛かる）。workspace 外のパッケージ用の設定 `ts-config/knip-package.json` を足した。詳細は [progress/04-implementation-notes.md](progress/04-implementation-notes.md)。
- 2026-12-17（Step3 完了）: lizard・vulture・jscpd・grimp の collector を足した。スキル間の複製用にカテゴリ `intentional-copy` を `findings.CATEGORIES` に足し、全関数の値を `temp/static-analysis/functions.json` に書く形にして Step5 に反映した。詳細は [progress/03-implementation-notes.md](progress/03-implementation-notes.md)。
- 2026-12-17（Step2 完了）: collector の結果は `temp/static-analysis/collectors/<name>.json` に 1 ファイルずつ書く形にし、Step3・5 の本文に反映した。`templates/starter/` を除外に足した。詳細は [progress/02-implementation-notes.md](progress/02-implementation-notes.md)。
- 2026-12-17（Step1 完了）: 採用ツールを決定事項に足し、Step3・4 の分担を変えた（lizard・jscpd は Step3 で TS も扱い、Step4 は knip だけ）。全リポジトリの履歴が 2026-11-10 から始まることが分かり、Step5 の churn の記述を直した。詳細は [progress/01-research-results.md](progress/01-research-results.md)。
