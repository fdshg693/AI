---
type: Plan Step
status: implementing-done
---

# Step 4: 版が上がったコミットでヘルプページを自動ビルドする pre-commit タスク

> [03-help-as-ssot.md](03-help-as-ssot.md) の生成器（`python -m skill_tools.cli.help_doc`）と `.prettierignore` の除外が前提。`plans/precommit-followups`（同じ `precommit/__main__.py` の preflight・`--all` を触る）の進み具合を着手時に確認する（[00-overview.md](00-overview.md) の「進め方」）。

## やること

- `maintenance/scripts/precommit/__main__.py` の `FIX_TASKS` に、`tool-version-bump` の後に走るタスク（例: `skill-tools-help-doc`）を足す。`globs=("tools/**",)`、`after=("tool-version-bump",)`。
- タスク本体（新規 `maintenance/scripts/release/build_skill_tools_help.py`）は、origin が `tools` サブモジュールで、インデックス上の `tools/skill-tools/pyproject.toml` の版が `HEAD` と異なる（このコミットで版が上がった。自動・手動どちらのバンプも）場合だけ動く。生成器で `docs/cli-reference.md` を書き直し、差分があれば自分で `git add` する。版が変わらないコミットでは何もしない。
- **安全チェックは preflight に置く**: `precommit/__main__.py` は、fix のどのタスクも書き込む前に `preflight()` でまとめて拒否する設計になっている。次の条件を preflight に足す。
  - 条件: skill-tools の版がこのコミットで変わる予定（bump の予定がある、またはインデックスの版が HEAD と違う）。
  - 条件を満たし、次のどれかに当たれば、何も書かずに失敗させる。
    - 生成物 `docs/cli-reference.md` に未ステージの変更がある。
    - `tools/skill-tools/skill_tools/` に未ステージの変更がある（部分ステージで、インデックスに無いヘルプが生成物に入るのを防ぐ）。
    - 一時インデックスでのコミット（`git commit -- <path>`）である。
  - タスク本体には、版が変わったかの判定と、生成・`git add` だけを置く。
- **`--all`（CI）での挙動**: `precommit fix --all` では、ステージの状態に関係なく生成物を決定的に再生成する（版の比較をしない）。CI（`.github/workflows/umbrella-check.yml`）はこのあと `git submodule foreach git diff --exit-code` を実行するため、コミット済みの生成物が最新でなければ CI が落ちる。これを「生成し忘れ」の検出として使う。
  - CI の Python がアンブレラの `.python-version`（3.13）と同じであることを確かめる。違えば、`--all` では版の行だけを比べる。
- 読み取り専用の検査を `CHECK_TASKS` に足す。インデックス上の `docs/cli-reference.md` の先頭に書かれた版が、`pyproject.toml` の版と一致するかを見る（手編集や生成し忘れの検出）。
- `maintenance/scripts/tests/` にテストを足す。
  - 版の変化あり → 生成してステージする。
  - 版の変化なし → 何もしない。
  - 生成物またはソースに未ステージの変更がある → preflight が拒否する。
  - 一時インデックス → preflight が拒否する。
  - `--all` → 再生成する。
- 動作確認として、skill-tools のファイルを 1 行変えたダミーのコミットを作業ブランチで作り、生成物が同じコミットに入ること（Step3 で生じた版のずれが解消されること）を確かめる。確認後、そのコミットは捨てる。

## 読むべきファイル・実行推奨Grep

**既存の仕組みに合わせるため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py`
  - 冒頭の docstring
  - `Task` の `after`・`call`・`globs`
  - `preflight()` の組み立て
  - `--all` の分岐
  - origin ごとのスコープ
- 読む: `maintenance/scripts/release/bump_tool_versions.py`
  - HEAD とインデックスの版の比較
  - 未ステージ変更・一時インデックスの判定（preflight から呼ばれている関数）
  - 失敗時の復元
  - `git add` のやり方
- 読む: `maintenance/scripts/repo_git.py` — `scoped_staged_files`・`staged_in_origin`
- 読む: `maintenance/lefthook/submodule.yml` — preflight → fix（並列）→ format（prettier）の順序と `stage_fixed`
- 読む: `.github/workflows/umbrella-check.yml` — `precommit fix --all` と、その後の diff 検査

**テストの型（優先度: 中）**

- 読む: `maintenance/scripts/tests/test_bump_tool_versions.py`・`test_precommit_boundary.py` — 一時 git リポジトリでの検証の組み方と、タスク一覧・preflight の検証

## 触るファイル

### 新規

- `maintenance/scripts/release/build_skill_tools_help.py` — 版の変化の判定・生成・`git add`・preflight 用の判定関数
- `maintenance/scripts/check/check_skill_tools_help.py` — 生成物の版の一致を検査
- `maintenance/scripts/tests/test_build_skill_tools_help.py`

### 変更

- `maintenance/scripts/precommit/__main__.py` — FIX/CHECK タスク、preflight への条件、docstring のタスク一覧
- `maintenance/scripts/justfile` — 単体で実行するレシピ（`skill-tools-help-doc`）
- `maintenance/scripts/AGENTS.md` — `release/`・`check/` の新しいモジュールの説明
- `maintenance/scripts/tests/test_precommit_boundary.py` — タスク一覧と preflight の追従
- `maintenance/docs/tool-conventions.md` — ルール更新ポイント

## 決定事項・注意点／落とし穴

- **トリガーは「版の変化」**: 依頼どおり、skill-tools のファイルが触られただけでは生成せず、版が上がったときに生成する。
  - 実際には、skill-tools を触るコミットはほぼ毎回自動パッチバンプされるので、ほぼ毎回生成される。
  - 自動バンプがあるので、版を上げずにヘルプの文言だけ変えるコミットは起こらず、生成の取りこぼしは無い。
- **`git add` はタスクが自分で行う**: lefthook の `stage_fixed` は、既にステージ済みのファイルしか再ステージしない。
- **Python の版**: 生成はアンブレラの uv 環境（`.python-version` = 3.13）で行う。コミット時の CHECK は、本文の完全一致ではなくファイル先頭の版だけを見る。
- アンブレラ側のポインタ更新コミットでは走らない（origin が tools のときだけ）。tools を単独で clone した環境では pre-commit 自体が走らないので、生成されない（skill-tools の README に「生成はアンブレラから」と書く）。

## ルール更新ポイント

- `maintenance/docs/tool-conventions.md`: 「skill-tools の `docs/cli-reference.md` は、版が上がるコミットで pre-commit が生成する。手編集しない」を 1 段落足す。`maintenance/docs/index.md` は pre-commit の `maintenance-docs-index` が更新する。
- `maintenance/scripts/AGENTS.md`・`precommit/__main__.py` の docstring: 新しいタスクとモジュールを足す。

## 進め方

- メインのエージェントが実行する。TODO は 1 つ（タスク・preflight・検査・テスト・設定）で、アンブレラ本体の 1 コミットにする。その後、上の動作確認を行う。

## 計画との差分

- `test_precommit_boundary.py` は変えず、タスク一覧・preflight・生成とステージ・`--all` 相当の検証は新規の `test_build_skill_tools_help.py` に置いた（境界テストの架空アンブレラには skill-tools が無いので、新タスクは何もしない）。
- skill-tools の README には足さず、既存の `tools/skill-tools/AGENTS.md` の記述（版が上がるコミットではアンブレラの pre-commit が作り直す）と `tool-conventions.md` の段落で足りるとした（このステップをアンブレラ 1 コミットに保つため）。詳細は [progress/04-precommit-notes.md](progress/04-precommit-notes.md)。
