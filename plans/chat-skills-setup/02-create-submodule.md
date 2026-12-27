---
type: Plan Step
---

# Step 2: サブモジュールを作り、アンブレラにつなぐ

> [00-overview.md](00-overview.md) の続き。

## やること

空の骨組みで `chat-skills/` を作り、ほかのサブモジュールと同じ操作（ブランチ・フック・プラン・検査）が効く状態にする。続けて、次のプランとラフプランを新しいリポジトリの `plans/` へ移す。

## 読むべきファイル

- 前例（最優先）: `git show 5ed071e`（`experiments` の登録。直したファイルの一覧）
- 骨組みの写し元: `mcps/` と `experiments/` の `AGENTS.md`・`CLAUDE.md`・`lefthook.yml`・`.gitignore`・`.links.yaml`・`plans/AGENTS.md`
- 走査から外す仕組み: `maintenance/scripts/skill/util/skill_frontmatter.py`（`NOT_SKILL_MARKERS`）と `skill_version_bump_check.py`。後者はステージ済みのパスを直接集めるので、目印だけでは外れない可能性がある
- 手で並べている一覧の洗い出し: `rg -n 'experiments' --hidden -g '!.git' -g '!experiments/**'` と `rg -n 'mcps' --hidden -g '!.git' -g '!mcps/**'` の両方。`experiments` は `README_EN.md`・`CONTRIBUTING.md` に載っていないので、片方だけでは漏れる

## 触るファイル

新規（`chat-skills/`）:

- `README.md`・`AGENTS.md`・`CLAUDE.md`・`LICENSE`・`lefthook.yml`・`.gitignore`・`.gitattributes`・`.links.yaml`
- `plans/AGENTS.md`・`plans/CLAUDE.md`
- `.claude/skill-tools.hooks.example.yaml`（無いと `just sub-agent-hooks-install` の対象にならない）
- `skills/`・`probes/`（どちらにも走査から外す目印を置く）

変更（アンブレラ）:

- `.gitmodules`
- サブモジュールの一覧: `AGENTS.md`・`README.md`・`README_EN.md`・`CONTRIBUTING.md`・`justfile`・`maintenance/lefthook/submodule.yml`・`maintenance/docs/`（`repo-layout.md`・`branch-and-pr-workflow.md`・`gh-actions-lifecycle.md`）・`maintenance/plugin/skills/committing/SKILL.md`・`maintenance/plugin/skills/exploring-this-repo/SKILL.md`・`maintenance/scripts/tests/real_hooks.py`
- 方針: `maintenance/docs/claude-code-first-skills.md`・`maintenance/docs/skill-md-commits.md`
- ローカル設定の宣言: `registry/local-configs.yaml`・`registry/device-setup.yaml`（`checkout-agent-hooks` の `covers`）
- 走査の対象外: `maintenance/scripts/skill/util/` の 2 ファイルと、そのテスト（`maintenance/scripts/tests/test_workspace_copies.py` 等）

## 決定事項・注意点／落とし穴

- GitHub リポジトリの作成と最初の push は外から見える操作なので、直前にユーザーの了承を取る。サブモジュールとして記録するコミットは、先に push されていないとほかの端末と CI で取れない。
- `main` への直接コミットは pre-commit が止める。最初のコミットは、サブモジュールにフックを入れる前に作る。その後 `main` と、この端末の作業ブランチを揃える（`just branch-switch --create`）。
- `maintenance/docs/index.md` は生成物なので手で直さない。
- ほかの人の未コミットの変更を一緒にコミットしない。`maintenance/plugin/skills/` の `SKILL.md` を含むコミットは、`skills`・`tools`・`agent-compat`・`workflow` に未コミットの変更があると止まる。止まったら待つか、ユーザーに相談する。

## ルール更新ポイント

- 概要の「ルール更新ポイント」のうち、Step 2 と書いたもの。

## 作業単位

- [x] アンブレラの走査から `chat-skills/skills/` を外す仕組みとテスト（アンブレラ）
- [x] 骨組みを作り、了承を得て push し、`main` と作業ブランチを揃える（`chat-skills`）
- [x] サブモジュールとして登録し、一覧とルールを直す（アンブレラ）
- [ ] 生成処理を伴う 4 ファイル（`committing`・`exploring-this-repo` の `SKILL.md`、`registry/local-configs.yaml`・`device-setup.yaml`）をコミットする。`agent-compat`・`workflow` にある別の作業の未コミットの変更が片付くまで、フックが止める（変更は作業ツリーにある）
- [x] `just sub-init`・`just branch-status`・`just plans`・`just links-check` に新しいサブモジュールが出て、試しの `SKILL.md` に `meta` が足されないことを確かめる（直しが出たときだけコミット）
- [x] 残り 2 つのプランを `chat-skills/plans/` へ移す（移動先でコミットしてから、アンブレラ側を消す）

## 中断メモ

- **済んだこと**: リポジトリの作成と push、サブモジュールの登録（`02ae034`）、残り 2 つのプランの移動
- **残り**: 作業単位の未チェックの 1 項目（4 ファイルのコミット）
- **次にやること**: 4 ファイルと `chat-skills` のポインタをステージし、ラッパーでコミットする。続けて Step 3 へ進む
- **再開条件**: `skills`・`tools`・`agent-compat`・`workflow` に別の作業の未コミットの変更が無く、ポインタも揃っていること。Step 3 も同じ条件が要る

## 進め方

- **実行主体**: メインエージェント。コミットは `committing` スキルの 2 段階の手順。
