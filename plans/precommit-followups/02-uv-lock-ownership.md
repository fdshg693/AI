---
type: Plan Step
status: implementing-done
---

# Step 2: `uv.lock` をポインタ更新のコミットで作る

> [00-overview.md](00-overview.md) の続き。

## やること

ツールの版上げのあと、後段のジョブの `uv run` がワークスペースを再ロックし、アンブレラの `uv.lock` が未ステージで残る問題を直す。

1. フックから起動する `uv run` をすべて `--frozen` にして、フックが `uv.lock` を書き換えないようにする（lefthook から呼ばれる justfile の中まで追う）。
2. アンブレラの `pre-commit` に、fix グループの後・format の前に走る piped ジョブ `uv lock` を足す。ワークスペースのメンバーを持つサブモジュールの gitlink か、ルートの `pyproject.toml` がステージされたときだけ走る。`uv lock --check` が失敗したときだけ `uv lock` を流し、`uv.lock` をステージする。

保証するのは「フックが `uv.lock` を作業ツリーに残さない」こと。手で叩く `uv run`（`uv run pytest`、`--frozen` の無い just レシピ）は今後も `uv.lock` を書き換える。そうして作業ツリーに残った `uv.lock` も、次のポインタ更新のコミットでフックが正しい内容にしてステージする。

## 読むべきファイル・実行推奨Grep

**再ロックがどこで起きるかを確かめるため（優先度: 高）**

- 読む: `lefthook.yml`、`maintenance/lefthook/submodule.yml` — `uv run` を直接書いているジョブ（ruff format、skills plugin index）と、`just --justfile ...` で呼ぶ先の justfile
- 読む: `maintenance/scripts/justfile` — `precommit-preflight`・`precommit-fix`・`precommit-check`・`scan-staged-secrets`。`links-*`・`branch-*` は既に `--frozen`
- 読む: `agent-compat/hooks/agent-tooling/justfile` の `generate` — `regenerate hook generated files` ジョブから呼ばれる `uv run python .../build.py`（`--frozen` なし）
- Grep: lefthook の `run:` から呼ぶ justfile をすべて列挙し、その中の `uv run` を見る（`.github/workflows/justfile` は `gh aw` だけで対象外）
- 読む: `maintenance/scripts/release/bump_tool_versions.py` の `bump_command()`・`apply()` — 版上げ自体は `uv version --frozen` で lock を書かない。`apply()` の `repo_git.add_paths` と失敗時の `restore` が、タスクが自分の出力をステージする形の手本

**ジョブとタスクの足し方を確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py` の `Task`・`FIX_TASKS`・`PHASES`・`select()`・`preflight()`・`main()` の `--all` の扱い
- 読む: `maintenance/scripts/repo_git.py` の `submodule_paths()`・`submodule_urls()`・`submodule_freshness_errors()`・`temporary_hook_index()`・`_clean_env()` — `submodule_freshness_errors` は checkout されていないサブモジュールを黙って飛ばす
- 読む: `lefthook.yml` の `&precommit_fix_glob` — preflight と fix のジョブに付いた glob。ここに無いパスだけのコミットではジョブ自体が走らない

**前提を確かめるため（優先度: 中）**

- 読む: `pyproject.toml` の `[tool.uv.workspace] members` — メンバーは `tools`・`workflow`・`agent-compat`・`skills`（`skills/plugins/cc-knowledge/skills/writing-skill-web`）・`mcps` にある（2026-12-16 時点）
- 読む: `maintenance/docs/repo-layout.md` の「`uv lock` の前に必ず初期化する」— 未初期化のサブモジュールのメンバーは `uv lock` から黙って落ちる
- 読む: `.github/workflows/umbrella-check.yml` — `uv lock --check` と `precommit fix --all` の流れ

## 触るファイル

### 新規

- `maintenance/scripts/release/` の下に `uv lock` のモジュール（名前は実装時に既存の命名に合わせる）— メンバーの `pyproject.toml` からメンバーを持つサブモジュールの集合を求める関数、`uv lock --check` → 必要なら `uv lock` → `uv.lock` をステージする `main()`

### 変更

- `agent-compat/hooks/agent-tooling/justfile` — `generate`（と、フックから呼ばれるなら `check`）の `uv run` を `--frozen` にする。サブモジュールの中なので、`agent-compat` でコミット → アンブレラでポインタ更新の 2 段階
- `maintenance/scripts/justfile` — `precommit-preflight`・`precommit-fix`・`precommit-check`・`scan-staged-secrets` を `uv run --frozen` にする。`precommit-lock` レシピを足す
- `lefthook.yml` — `uv run ruff format`・`uv run python .../skills_plugin_index.py` を `--frozen` にする。fix グループの後に piped ジョブ `uv lock`（`precommit-lock`）を足す。`&precommit_fix_glob` とそのジョブの glob に `pyproject.toml` と `mcps` を足す
- `maintenance/lefthook/submodule.yml` — `uv run --project .. ...` の 2 か所を `--frozen` にする（`uv lock` ジョブは足さない）
- `maintenance/scripts/precommit/__main__.py` — `lock` フェーズ（`uv-lock` タスク 1 つ、`umbrella_only`）を足す。preflight は fix と lock の両方のタスクを見る。`--all` では `lock` フェーズを何もせずに終える
- `maintenance/scripts/tests/test_precommit_main.py` — 選択と preflight の単体テスト
- `maintenance/scripts/tests/test_precommit_boundary.py` — 「ポインタ更新のコミットに `uv.lock` が入る」「メンバーを持つサブモジュールが未 checkout なら止まる」のケース
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md`、`maintenance/docs/branch-and-pr-workflow.md`、`maintenance/plugin/skills/committing/SKILL.md`、`maintenance/scripts/AGENTS.md` — ルール更新ポイントのとおり

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                 | 理由                                                                                                                                                                         |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| フックの `uv run` は全部 `--frozen`。`--no-sync` は使わない                                                                                                                          | `--frozen` は lock を検証・更新しないが venv への sync はする。`--no-sync` だと新しい clone で依存が足りずにフックが落ちる                                                   |
| `UV_FROZEN` を lefthook の `env:` で渡す形にはしない                                                                                                                                 | justfile のレシピを手で叩いたときも同じ挙動にする。`--frozen` を明示した既存の `links-*` に揃える                                                                            |
| `uv lock` は fix グループの中ではなく、その後の piped ジョブにする                                                                                                                   | fix グループは並列で、ほかのジョブの `stage_fixed`（`git add`）と `index.lock` を取り合う。`uv lock` は数秒かかるので重なりやすい                                            |
| 起動条件は、メンバーを持つサブモジュールの gitlink とルートの `pyproject.toml` のステージ。メンバーを持つサブモジュールの集合は、決め打ちせず `pyproject.toml` の members から求める | メンバーの増減に追随する。今は `skills`・`tools`・`agent-compat`・`workflow`・`mcps`                                                                                         |
| 先に `uv lock --check` を流し、通れば何もしない                                                                                                                                      | `skills` のポインタ更新のように lock が変わらないコミットで、ネットワーク不通のために止まらないようにする                                                                    |
| `uv.lock` の未ステージの変更は上書きしてステージする。止めるのは「`uv.lock` がステージ済みで、さらに未ステージの変更もある」ときだけ                                                 | `uv.lock` は純粋な生成物で、手の `uv run` が日常的に書き換える。止めると「手作業なしで入る」という要件を満たせない。ステージ済みのものは利用者が選んで入れたので上書きしない |
| メンバーを持つサブモジュールが 1 つでも未 checkout なら preflight で止める。鮮度検査（`HEAD` が gitlink と一致・未コミットなし）も、`GITLINKS` ではなくこの集合で行う                | 未初期化のメンバーは `uv lock` から黙って落ち、壊れた `uv.lock` をステージしてしまう。今の `GITLINKS` には `mcps` が無い                                                     |
| `uv lock` が失敗したら（ネットワーク不通など）ジョブを失敗にし、`uv lock` を手で流してステージするよう出す                                                                           | lock を半端に書いたままにしない。CI の `uv lock --check` は残す                                                                                                              |
| `--all`（CI）では `lock` フェーズは何もしない                                                                                                                                        | CI は別のステップで `uv lock --check` を見る。CI で `uv lock` を書いても意味が無い                                                                                           |

- `--frozen` のまま、版上げしたメンバーの `pyproject.toml` と古い `uv.lock` の版が食い違った状態で、同じフックの後段（format・check）の `uv run --frozen` が通るかを、このステップの中で実験で確かめる。`test_precommit_boundary.py` は削った lefthook 設定で `uv run` を経由しないので確認にならない。`rough/real-hooks.py` の版上げケース（`normal`・`commit_all` など）をこのステップで流す
- `uv lock` の子プロセスには `repo_git._clean_env()` 相当で、フックの `GIT_INDEX_FILE` などを落とした環境を渡す
- 起動条件にルートの `pyproject.toml` を含めるので、ルートの `pyproject.toml` だけを直すアンブレラのコミットでも、メンバーを持つサブモジュール全部の鮮度検査が掛かるようになる。ドキュメントに書く
- `lefthook.yml` の preflight の glob に `pyproject.toml`・`mcps` を足すので、preflight はこれらのコミットでも走る。`__main__.py` の Task 側の glob と、lefthook 側の glob を同じ変更で揃える
- 一時 index（`git commit -- <path>`）で `uv lock` が要るなら preflight で止める（本物の index に残らないため）
- アンブレラの `uv.lock` を書くのはアンブレラのコミットだけ。`uv lock` ジョブを `submodule.yml` に置かないことと、`select()` の `umbrella_only` の両方で担保する

## 実行中に判明した変更

- `agent-compat` の `build.py` も中で `uv run ruff` を起動していたので、`--frozen` にした（justfile だけでは足りなかった）
- `uv.lock` がステージ済みで未ステージの変更もあるとき、フックの中では止まらない。lefthook が未ステージ分を先に退避するので、正しい `uv.lock` をコミットし、退避分は未ステージのまま戻る。止めるのは `precommit-lock` を手で流したときだけ
- ルートの `pyproject.toml` に未ステージの変更があるときも preflight で止める（`uv lock` が作業ツリーを読むため）
- ポインタ更新のケース 4 つは、06 を待たずに `rough/real-hooks.py` へ足した（06 に反映済み）
- 詳細: [progress/02-implementation-notes.md](progress/02-implementation-notes.md)

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`「コミット元の境界」: 「例外として…`uv.lock`が作業ツリーで変わることがある（未解決…）」を消し、「フックの `uv run` は `--frozen`。アンブレラのポインタ更新のコミットで `uv lock` ジョブがステージする」と書く。ルートの `pyproject.toml` だけのコミットでも鮮度検査が掛かることも書く。「止まったときの対処」に、メンバーを持つサブモジュールが未 checkout のとき・`uv lock` が失敗したときのメッセージを足す
- `maintenance/docs/repo-layout.md` 「コミットは 2 段階」の手順 2: 「`uv.lock` が変わっていることがあるので、一緒にステージする」を「フックが `uv lock` してステージする」に変える。鮮度検査の対象の一覧（`skills`・`tools`・`agent-compat`・`workflow`）に `mcps` を足す
- `maintenance/plugin/skills/committing/SKILL.md` の手順 2: 同上
- `maintenance/docs/branch-and-pr-workflow.md`: 「`branch-*`・`links-*` は `uv run --frozen`」の記述に、フックのレシピも `--frozen` になったことを揃える
- `maintenance/scripts/AGENTS.md`: `release/` に足すモジュールと、`precommit` の `lock` フェーズを各ディレクトリの説明に足す

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「フックの `uv run` を `--frozen` にする（`agent-compat` の justfile を含む）＋ハーネスの版上げケースで確認」「`lock` フェーズ・ジョブと preflight」「境界テスト」「ドキュメント」の 4 項目。最初の 1 項目だけでも作業ツリーに `uv.lock` が残る問題は止まるので、先にコミットしてよい（`agent-compat` の分は 2 段階コミット）。
