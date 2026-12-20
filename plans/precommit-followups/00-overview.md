---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-windows-and-known-failures.md](01-research-windows-and-known-failures.md) — Windows で本物のフックを流す・既存テスト失敗の再現確認
- [x] [02-uv-lock-ownership.md](02-uv-lock-ownership.md) — `uv.lock` をフックで再ロックさせず、ポインタ更新のコミットで作ってステージする
- [x] [03-stage-catalog-md.md](03-stage-catalog-md.md) — 再生成した `CATALOG.md` を同じコミットにステージする
- [x] [04-local-configs-deinit.md](04-local-configs-deinit.md) — 未 checkout のサブモジュールを `local-configs-check` の対象から外す
- [x] [05-dirty-gitlink-precheck.md](05-dirty-gitlink-precheck.md) — 汚れたサブモジュールの gitlink を、コミットラッパーが lefthook より前に止める
- [x] [06-real-hooks-harness.md](06-real-hooks-harness.md) — 本物のフックのハーネスを常設し、02〜05 のケースを足して Linux・Windows で流す

# pre-commit の境界まわりの残課題 実装プラン - 概要

> ラフプラン: [rough/01-found-issues.md](rough/01-found-issues.md)。コミット元の境界（preflight / fix の分離）の検証中に見つけた、範囲外の不具合と未検証の点を片付ける。

## 要件

- Windows で、コミット元の境界の変更が本物の lefthook・`just`・PowerShell の経路で動くことを確かめ、落ちたものは直す。
- サブモジュールのコミット後にアンブレラの `uv.lock` が作業ツリーに残らないようにし、ポインタ更新のコミットで手作業なしに `uv.lock` が入るようにする。
- `skills` で SKILL.md をコミットしたとき、再生成した `CATALOG.md` で止まらずに 1 回でコミットが通るようにする。
- deinit したサブモジュールがあっても `local-configs-check` が誤検知しないようにし、汚れたサブモジュールの gitlink をコミットしようとしたときに原因の分かるメッセージで止める。

## 実装ステップ

1. [01-research-windows-and-known-failures.md](01-research-windows-and-known-failures.md) — 調査。Windows で `rough/real-hooks.py` を流し、`test_registered_cli_versions.py` の `aim`・`icw` の失敗を macOS で再現する。落ちたケースから直すものは、このステップの結果で 02〜06 に足すか新しいステップを作る
2. [02-uv-lock-ownership.md](02-uv-lock-ownership.md) — フックの `uv run` を `--frozen` にし、アンブレラの fix に `uv-lock` タスクを足す
3. [03-stage-catalog-md.md](03-stage-catalog-md.md) — `skills-catalog-md` が書いた `CATALOG.md` をコミット元の index へ `git add` する
4. [04-local-configs-deinit.md](04-local-configs-deinit.md) — `.gitmodules` にあって checkout されていないサブモジュールの配下を、検査から外す
5. [05-dirty-gitlink-precheck.md](05-dirty-gitlink-precheck.md) — committing の `commit.py` に、lefthook を起動する前の検査を足す
6. [06-real-hooks-harness.md](06-real-hooks-harness.md) — ハーネスを `maintenance/scripts/tests/` へ移し、02〜05 のケースを足して両 OS で流す

01 は他と独立に先に流す（境界の変更そのものが Windows で動くかを先に知るため）。02〜05 は互いに独立で、01 と並行してよい。ただし 02 と 03 は同じ「タスクが自分の出力を明示的にステージする」形を使うので、02 → 03 の順に進めて 03 は 02 の形に合わせる。06 は 01〜05 の完了後（06 で `rough/real-hooks.py` を移すので、01 の実行が済んでから）。

## 主要な決定事項

| 決定                                                                                                                                                                                                                            | 理由                                                                                                                                                                                                        |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `uv.lock` はアンブレラのポインタ更新のコミットで作る。サブモジュールのコミットのフックは `uv run --frozen` で再ロックしない                                                                                                     | `uv.lock` はアンブレラが持つ生成物（[repo-layout「生成物の所有権」](../../maintenance/docs/repo-layout.md#生成物の所有権)）。サブモジュールのコミットはアンブレラに書かない、という境界の不変条件に合わせる |
| フックが作り直した生成物で、もともとステージされていなかったもの（`uv.lock`・`CATALOG.md`）は、タスク自身が `repo_git.add_paths` でステージする                                                                                 | lefthook の `stage_fixed` はジョブの `{staged_files}`（ステージ済みのファイル）しか `git add` し直さない。`bump_tool_versions` が同じ形を既に使っている                                                     |
| `uv lock` は fix グループの後の piped ジョブにする。メンバーを持つサブモジュール（`pyproject.toml` の members から求める。今は `skills`・`tools`・`agent-compat`・`workflow`・`mcps`）の鮮度と checkout を preflight で確かめる | 並列の `stage_fixed` と `index.lock` を取り合わないため。未初期化のメンバーは `uv lock` から黙って落ちる                                                                                                    |
| フックが保証するのは「フック自身が `uv.lock` を作業ツリーに残さない」ことまで。手の `uv run` が書き換えた `uv.lock` は、次のポインタ更新のコミットで上書きしてステージする                                                      | `uv.lock` は純粋な生成物。手の `uv run` に `--frozen` を強いるのは範囲外                                                                                                                                    |
| パス指定コミット（一時 index）で上の生成物が変わるときは preflight で止める                                                                                                                                                     | 一時 index に `git add` しても本物の index に残らない。SKILL.md の補完・版上げと同じ扱いにする                                                                                                              |
| 集約生成の鮮度検査（gitlink のコミットから読む形への作り直し）は対象外                                                                                                                                                          | 全生成器の入力層を作り直す規模。止まるのが煩わしくなったら別プランにする（ラフプランのとおり）                                                                                                              |
| 汚れた gitlink の検出は lefthook の外（committing の `commit.py`）に置く                                                                                                                                                        | lefthook は最初のジョブより前に未ステージの変更を退避し、そこで止まる。lefthook の中には差し込めない（05 で確認済み。退避だけを無効にする設定は無い）                                                       |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照。パスはアンブレラのルートから）

### 新規

- `maintenance/scripts/tests/real_hooks.py`（`plans/precommit-followups/rough/real-hooks.py` から移し、移し元は削除）
- `maintenance/scripts/release/` の下の `uv lock` のモジュール（02）

### 変更

- `lefthook.yml`、`maintenance/lefthook/submodule.yml`
- `agent-compat/hooks/agent-tooling/justfile`（サブモジュール。2 段階コミット）
- `maintenance/scripts/justfile`
- `maintenance/scripts/precommit/__main__.py`
- `maintenance/scripts/plugin_meta/generate/generate_skills_catalog_md.py`
- `maintenance/scripts/check/check_local_configs.py`、`maintenance/scripts/repo_git.py`
- `maintenance/plugin/skills/committing/scripts/commit.py`、`maintenance/plugin/skills/committing/SKILL.md`
- `maintenance/scripts/tests/test_precommit_boundary.py`、`test_precommit_main.py`、`test_check_local_configs.py`、`test_repo_git.py`
- `maintenance/docs/lefthook-automation.md`、`maintenance/docs/repo-layout.md`、`maintenance/docs/branch-and-pr-workflow.md`
- `maintenance/scripts/AGENTS.md`、`registry/local-configs.yaml`（コメント）

## ルール更新ポイント

- `maintenance/docs/lefthook-automation.md`（02・03・05）: 「コミット元の境界」の `uv.lock`・`CATALOG.md` の例外の記述を、解消後の動きに書き換える。「止まったときの対処」の表から `unstaged or untracked index inputs` の `CATALOG.md` の例を外し、`Failed to save unstaged changes` の行に `commit.py` の新しいメッセージを足す
- `maintenance/docs/repo-layout.md`（02）: 「コミットは 2 段階」の手順 2 の「`uv.lock` も一緒にステージする」を、フックが入れる形に書き換える。鮮度検査の対象の一覧に `mcps` を足す
- `maintenance/docs/branch-and-pr-workflow.md`（02）: `--frozen` のレシピの記述にフックのレシピを揃える
- `maintenance/scripts/AGENTS.md`（02・06）: `uv lock` のモジュール、`precommit` の `lock` フェーズ、`tests/real_hooks.py`（pytest でないスクリプト）を足す
- `registry/local-configs.yaml` の先頭コメント（04）: 未 checkout のサブモジュールの配下は手元では飛ばすことを足す
- `maintenance/plugin/skills/committing/SKILL.md`（02・05）: 同じく手順 2 の `uv.lock` の記述と、トラブル表を更新する（SKILL.md なので `meta.version` の更新はフックに任せる）
- `maintenance/docs/lefthook-automation.md`（06）: 本物のフックを流すハーネスの置き場所と使い方を 1 段落足す

## 進め方

- **TODO化**: 実装ステータスの各項目を 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節に書く。
- 01 は完了（2026-12-20）。Windows で 23 ケースすべて通過し、02〜05 の範囲は変わらない。`aim`・`icw` の失敗は Windows・WSL では再現せず、macOS での確認だけが残っている（後続ステップの前提ではない）。
- 02 は完了（2026-12-20）。Windows のハーネスで、サブモジュールのコミットが `uv.lock` に触れず、ポインタ更新のコミットに入ることを確認した。
- 03 は完了（2026-12-20）。Windows のハーネスで、SKILL.md のコミットが 1 回で通り、`CATALOG.md` が同じコミットに入ることを確認した。
- 05 は完了（2026-12-20）。`commit.py` が `git commit` の前に止め、判定が lefthook 2.1.9 の止まる条件と一致することを使い捨てのリポジトリで確認した。
- 06 は完了（2026-12-20）。`maintenance/scripts/tests/real_hooks.py` に移し、全 29 ケースが Windows と WSL で通ることを確認した。
