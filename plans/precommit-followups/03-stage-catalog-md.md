---
type: Plan Step
status: implementing-done
---

# Step 3: 再生成した `CATALOG.md` を同じコミットにステージする

> [00-overview.md](00-overview.md) の続き。[02-uv-lock-ownership.md](02-uv-lock-ownership.md) と同じ「タスクが自分の出力をステージする」形を使う。

## やること

SKILL.md をコミットすると、fix の `skills-catalog-md` が `CATALOG.md` を作業ツリーに書き直す。もともとステージされていない `CATALOG.md` は lefthook の `stage_fixed` に拾われず、`skills` では check の skills plugin index（`unstaged or untracked index inputs`）で止まり、`tools`・`agent-compat`・`workflow` では作業ツリーに黙って残る。フックの中では、生成結果がコミット元の index の `CATALOG.md` と違えば、書いて `git add` する。

対象の `CATALOG.md` は `skills/plugins/*/skills/`、`tools/_plugin/my-tools/skills/`、`agent-compat/_plugin/agent-compat-tools/skills/`、`workflow/_plugin/workflow-tools/skills/` にある（2026-12-16 時点）。

## 読むべきファイル・実行推奨Grep

**書き換えとステージの流れを確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/plugin_meta/generate/generate_skills_catalog_md.py` の `main()`・`build_catalog()` — `hook_origin()` でコミット元の `CATALOG.md` だけを書く。内容が同じでも毎回書いている
- 読む: `maintenance/scripts/repo_git.py` の `show()`（`rev=""` で index の内容）・`has_unstaged_change()`・`add_paths()`
- 読む: `maintenance/scripts/release/bump_tool_versions.py` の `preflight_errors()`・`apply()` — 未ステージの変更があるときの止め方と、ステージ・失敗時の戻し方の手本
- 読む: `maintenance/scripts/precommit/skills_plugin_index.py` の `validate()` — `plugins/` の未ステージを見て止める検査
- 読む: `maintenance/scripts/precommit/__main__.py` の `preflight()` — `temporary_hook_index()` のときの SKILL.md 補完の止め方

**並列ジョブとの競合を確かめるため（優先度: 中）**

- 読む: `maintenance/lefthook/submodule.yml` の fix グループ — `agent-compat` のコミットでは `regenerate hook generated files`（`stage_fixed`）が並列に走る。submodule.yml の `precommit fix` ジョブは glob が無いので、`stage_fixed` はステージ済みのファイル全部を `git add` し直す
- 読む: 02 で足した `maintenance/scripts/release/sync_uv_lock.py` の `preflight_errors()`・`sync()` — ステージと preflight の書き方を合わせる

## 触るファイル

### 変更

- `maintenance/scripts/plugin_meta/generate/generate_skills_catalog_md.py` — 生成結果を index の内容（`git show :<path>`）と比べる。フックの中では、違うときだけ作業ツリーに書いて `repo_git.add_paths` でステージし、失敗したら非 0 で終わる。フックの外（`just skills-catalog-md`・`--all`）は今までどおり作業ツリーに書くだけ
- `maintenance/scripts/precommit/__main__.py` — `skills-catalog-md` が選ばれ、生成結果が index と違う `CATALOG.md` について、(1) 作業ツリーに未ステージの変更があれば止める、(2) 一時 index なら止める、を preflight に足す
- `maintenance/scripts/tests/test_precommit_boundary.py` — 「サブモジュールで SKILL.md をコミットすると `CATALOG.md` が同じコミットに入る」「作業ツリーだけ新しく index が古い `CATALOG.md` もステージされる」「手で直した未ステージの `CATALOG.md` があると止まる」のケース（使い捨てのアンブレラの `registry/ai-tools.yaml` にプラグインを 1 つ足す必要があるかを確かめる）
- `maintenance/docs/lefthook-automation.md`、`maintenance/plugin/skills/committing/SKILL.md` — ルール更新ポイントのとおり

## 決定事項・注意点／落とし穴

| 決定                                                                                  | 理由                                                                                                                                                                    |
| ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| lefthook の glob に `CATALOG.md` を足して `stage_fixed` に拾わせる形は取らない        | `stage_fixed` はジョブの `{staged_files}`（glob で絞ったステージ済みのファイル）しか `git add` し直さない。未ステージの `CATALOG.md` は入らない                         |
| 書く・ステージするかは、生成結果と index の内容の差で決める（作業ツリーとは比べない） | 手で `just skills-catalog-md` を流したあとや、今までの挙動で止まったあとは、作業ツリーは新しく index だけが古い。作業ツリーと比べると書かずに終わり、check でまた止まる |
| 生成結果が index と違い、作業ツリーにも未ステージの変更があれば preflight で止める    | 生成で上書きしてステージすると、手の変更が黙って消える。今は check で止まるので気づけるが、変更後は気づけなくなる。`bump_tool_versions.preflight_errors` と同じ扱い     |
| ただし作業ツリーの内容が生成結果と同じなら止めない                                    | 上の「作業ツリーだけ新しい」状態。ステージするだけで手の変更は失われない                                                                                                |
| 一時 index（`git commit -- <path>`）で `CATALOG.md` が変わるなら preflight で止める   | 一時 index への `git add` は本物の index に残らない。SKILL.md 補完と同じ扱い                                                                                            |
| `git add` が `index.lock` で失敗したら、短い間隔で数回やり直してから失敗にする        | `agent-compat` のコミットでは `regenerate hook generated files` の `stage_fixed` と同じ index を取り合う。エラーは握りつぶさない                                        |

- `tools`・`agent-compat`・`workflow` では、今まで作業ツリーに黙って残っていた `CATALOG.md` が、コミットに入るようになる。挙動の変化としてドキュメントに書く
- 未追跡のファイルは `repo_git.has_unstaged_change()` が「差分なし」と答える。新しい `CATALOG.md` を取りこぼさないよう、`repo_git.show(root, "", path) is None` も見る（02 で踏んだ）
- `test_precommit_boundary.py` は Windows では出力の cp932 デコードで落ちる（既存の問題）。WSL・Linux で流す
- フックの外（`just skills-catalog-md`・CI の `--all`）の挙動は変えない

## 実行中に判明した変更

- 生成の入力は、フックの中では作業ツリーではなくコミットされる内容（index。ステージ済みの SKILL.md だけは作業ツリー）にした。作業ツリーから作ると、未ステージの SKILL.md の変更や未追跡のスキルが `CATALOG.md` に混ざってコミットされるため
- preflight は、`CATALOG.md` の未ステージの変更が生成結果と同じときに加えて、手動の `just skills-catalog-md` の出力と同じときも止めない
- `index.lock` のやり直しは `repo_git.add_paths` に入れた（版上げ・`uv.lock` のステージにも効く）。`repo_git.py` と `skill_frontmatter.py` も変更した
- `maintenance/docs/skill-md-commits.md` にも同じ記述があったので直した
- ハーネス（`rough/real-hooks.py`）の `submodule_skill_commit` の期待値を直し、`catalog_hand_edited`・`catalog_with_parallel_generate` を足した
- 詳細: [progress/03-implementation-notes.md](progress/03-implementation-notes.md)

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`「コミット元の境界」: `CATALOG.md` の項を「それを持つリポジトリのコミットで、index と違えば書き換えてステージする。手で直した未ステージの変更があれば止まる」に変える。「止まったときの対処」の `unstaged or untracked index inputs` の行から `CATALOG.md` の例を外し、`CATALOG.md` の未ステージの変更で止まったときの行を足す
- `maintenance/plugin/skills/committing/SKILL.md`: `CATALOG.md` を手でステージする記述があれば外す

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「生成とステージ＋preflight」「境界テスト」「ドキュメント」の 3 項目。
