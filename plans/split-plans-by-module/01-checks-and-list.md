---
type: Plan Step
---

# Step 1: 検査を全リポジトリの plans/ に広げ、一覧を作る

## やること

- アンブレラと各サブモジュール直下の `plans/`（リンクではない実体だけ）を列挙する共通の関数を作り、pre-commit と CI の lint をその全部に効かせる。
- `just plans` で、全リポジトリの未完了のプランを、リポジトリ・プラン名・`status`・今のステップ・`paused` の有無とともに表示する。
- アンブレラの生成処理の前の検査で、サブモジュールの差が `plans/` だけなら止めないようにする。
- `plans/` を対象外にしている検査を、サブモジュールの `plans/` でも対象外にする。

## 読むべきファイル・実行推奨Grep

**検査の呼ばれ方を知るため（優先度: 高）**

- 読む: `maintenance/scripts/check/check_plans.py`・`maintenance/scripts/tests/test_check_plans.py` — 今は `plans/` で始まるパスだけを見る
- 読む: `maintenance/scripts/repo_git.py` の `scoped_staged_files`・`submodule_paths` — サブモジュールのパスは `tools/plans/...` のように前置きが付く
- 読む: `maintenance/scripts/precommit/__main__.py` の `plans-check` — glob が `plans/**` で、`umbrella_only=True` のためサブモジュールのコミットでは必ず飛ばされる。glob だけ変えても動かない。サブモジュールの pre-commit からも同じ `precommit-check` が呼ばれる
- 読む: `plans/lint_plans.py` の `parse_frontmatter`・`Linter.run` — 一覧でも同じ読み取りを使う

**除外の書き方をそろえるため（優先度: 高）**

- Grep: `plans/`（`maintenance/scripts/`・`registry/models.yaml`・`.textgraph.toml`・`.prettierignore`・`workflow/agentflow-workflows/`、`*/output/*` は除く）
- 読む: `auto_refactor/config.py` の `plan_warnings` と呼び出し元 — `plans/` の直下だけを見て、対象外の一覧とのずれを警告している

## 触るファイル

- 新規: `maintenance/scripts/plans/` — ルートの列挙と一覧
- 新規: `maintenance/scripts/tests/test_plans_list.py`
- 変更: `maintenance/scripts/check/check_plans.py`・`tests/test_check_plans.py` — ルートごとに `--only` を呼ぶ。「アンブレラだけで動く」ことを確かめているテストも直す
- 変更: `maintenance/scripts/precommit/__main__.py` — `plans-check` の glob に `*/plans/**` を足し、`umbrella_only` を外す
- 変更: `maintenance/scripts/repo_git.py` の `submodule_freshness_errors`・`tests/test_repo_git.py` — `plans/` だけの差を無視する
- 変更: `.github/workflows/umbrella-check.yml` — 全ルートの lint と、新しいテスト
- 変更: `justfile`・`maintenance/scripts/justfile` — `plans` レシピ
- 変更: `check_versions.py`・`dependency_refresh_report.py`・`analysis/targets.py` — 除外
- 変更: `auto_refactor/cli.py`（`plan_warnings` に `plans` を渡している）・`config.py`・`scope.toml`・`AGENTS.md` とテスト
- 変更: `maintenance/docs/lefthook-automation.md`・`static-analysis.md`・`dependency-policy.md` — 除外の説明

## 決定事項・注意点／落とし穴

| 決定                                                               | 理由                                                                                                  |
| ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------- |
| ルートは「アンブレラと `submodule_paths` の直下の `plans/`」に限る | `templates/core/plans` はテンプレートの正本で、プランではない。`**/plans/**` のような glob で拾わない |
| リンクの `plans/` は数えない                                       | Step 3 までは全サブモジュールがアンブレラを指しており、同じプランを何度も検査・表示してしまうため     |
| lint は正本の `plans/lint_plans.py` をルートごとに呼ぶ             | テンプレートから配られたファイルなので、手元で複数ルート対応に変えると更新で衝突する                  |

- `lint_plans.py` は作業ツリーを読む。ルートごとに実行しても、`--only` を付ける限りほかの人の書きかけには止められない。
- `just plans` は、frontmatter が壊れたプランがあっても落とさず、そのプランを「読めない」と表示する。
- `plans/` だけの差かどうかは、HEAD とステージ済みポインタの間のコミットの差分と、作業ツリーの変更の両方で見る。ポインタが指すコミットが手元に無いなど、判定できないときは今と同じく止める。
- `.textgraph.toml` はリポジトリごとに読まれるので、アンブレラの除外はサブモジュールに効かない。除外しているのは廃止済みの `snapshot/` だけなので、サブモジュールには足さない。
- `auto_refactor` は別のプラン（`auto-refactor-improvements`）が変更中。最後の作業単位は、`workflow` に未コミットの変更が無く、相手が区切りにいるときに行う。それまで飛ばして Step 2 に進んでよい。
- 順番はどのサブモジュールにも `plans/` が無い状態で始める。移す前に検査を用意しておけば、Step 4 の移動をそのまま検査できる。
- `workflow` の変更は `agentflow-workflows` の版の更新を伴う（pre-commit が patch を上げる）。

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`: `plans-check` は「アンブレラだけ」という説明を直す。

## 実行中に判明した変更

- `registry/models.yaml` の `*/plans/**` の許可は Step 3 に移した。当たるファイルが無い間は `models-check` が警告し、このファイルのコミットには `workflow` などのポインタが最新である必要があるため。
- `analysis/collectors/jscpd.py` は変えない。外しているのは `plans/references/` のサンプルだけで、正本はアンブレラにしか無い。`.textgraph.toml` も上の注意点のとおり変えない。
- 「`plans/` だけの差を無視する」の変更は、同時に動いていた別セッションのコミット `f25440f` に入った（内容はそのまま）。

## 中断メモ

- **済んだこと**: `auto_refactor` 以外の作業単位すべて
- **残り**: `auto_refactor` の対象外と警告
- **次にやること**: `auto_refactor/cli.py` が `plan_warnings` に渡す `plans` を、サブモジュール直下の実体の `plans/` にも広げ、`scope.toml` の対象外に足す
- **それまでの影響**: `plan_warnings` はアンブレラの `plans/` しか見ないので、`skills/plans/` に移した `repo-learning-coach` を「終わったプランが対象外の一覧に残っている」と誤って警告する（Step 4 で移した）。プランは続いているので、`scope.toml` の対象外は消さない
- **再開条件**: `workflow` に未コミットの変更が無く、`auto-refactor-improvements` の Step 1 が区切りにあること。Step 2 は先に進めてよい

## 作業単位

- [x] ルートの列挙と `check_plans.py`・pre-commit・CI
- [x] 生成処理の前の検査で `plans/` だけの差を無視する
- [x] `just plans`
- [x] 検査と解析の除外設定
- [ ] `auto_refactor` の対象外と警告（`workflow` でコミットし、ポインタを更新する）

## 進め方

- **実行主体**: メインエージェント。
