---
type: Plan Step
---

# Step 2: `auto-refactor` の別ジョブ化と制限時間

> [00-overview.md](00-overview.md) の続き。

## やること

`maintenance/auto-refactor` のテストを別ジョブで 4 並列に流し、PR の全チェックを 5 分以内にする。あわせて、手で書いている全ワークフローのジョブに `timeout-minutes` を付ける。

## 読むべきファイル・推奨Grep

- テストの実行
  - `maintenance/scripts/check/run_workspace_tests.py`、`maintenance/scripts/justfile` の `workspace-test`
  - `.github/workflows/umbrella-check.yml` の `workspace-tests`
- 並列にしたときの安全性
  - `maintenance/auto-refactor/tests/conftest.py` — session スコープの `origin` はワーカーごとに作られる
  - `maintenance/auto-refactor/tests/test_campaign.py` の `test_resume_after_a_kill` — `os.fork` を使う
  - `rg -n "timeout|jobs" maintenance/auto-refactor/gate.toml maintenance/auto-refactor/tests`
- 依存を足す決まり: `maintenance/docs/dependency-policy.md`、`maintenance/docs/uv-workspace.md`

## 触るファイル

- 変更 `maintenance/auto-refactor/pyproject.toml` — `dev` に `pytest-xdist`
- 変更 `uv.lock`
- 変更 `maintenance/auto-refactor/tests/test_campaign.py` — `os.fork` をやめる
- 新規 `maintenance/scripts/check/ci_budget.py` — 別ジョブで流すメンバーの一覧
- 変更 `maintenance/scripts/check/run_workspace_tests.py` — 並列数の指定と、別ジョブのメンバーの除外
- 新規 `maintenance/scripts/tests/test_run_workspace_tests.py`
- 変更 `maintenance/scripts/justfile` — コメント
- 変更 `maintenance/scripts/AGENTS.md` — `run_workspace_tests.py` の説明と `ci_budget.py`
- 変更 `maintenance/auto-refactor/README.md` — テストの流し方（今は「直列で 5 分ほど」とある）を、並列のコマンドに直す
- 変更 `.github/workflows/umbrella-check.yml` — ジョブの追加と `timeout-minutes`
- 変更 `.github/workflows/` の `skill-site.yml`・`openrouter-site.yml`・`tools-site.yml`・`codex-issue-triage.yml`・`pr-agent.yml` — `timeout-minutes`
- 変更 `tools/.github/workflows/tool-release.yml` — `timeout-minutes`
- 変更 `maintenance/docs/ci-policy.md`・`tool-conventions.md` — 分け方

## 決定事項・注意点

### ジョブの分け方

- 新しいジョブの名前は `auto-refactor-tests`。Step 4 で必須チェックの名前になるので、後から変えない。
- 別ジョブで流すメンバーは `ci_budget.py` の一覧にだけ書く。`run_workspace_tests.py` に、一覧のメンバーを除いて流すオプションを足し、`workspace-tests` ジョブが使う。ワークフローにはメンバー名を除外用に書かない。
- 一覧に足したのにジョブを足し忘れると、そのテストはどこでも動かなくなる。一覧の全メンバーが `umbrella-check.yml` のどこかで流れていることを `test_run_workspace_tests.py` で確かめる。
- 引数なしの `just workspace-test` は、今までどおり全メンバーを流す。

### 並列

- 並列数はオプションで渡し、`pytest-xdist` の無いメンバーには渡さない。ジョブで流すときは 4（公開リポジトリの標準ランナーの CPU 数）、割り振りは `worksteal`。
- `os.fork` を使うテストは、xdist のワーカーがスレッドを持つため、子プロセスが止まるおそれがある。fork しない形（新しい Python プロセスでキャンペーンを動かし、途中で SIGKILL する）に書き換える。「SIGKILL された後に、採用した状態から続けられる」という確認の中身は変えない。今のテストはフィクスチャと台本を fork で引き継いでいるので、新しいプロセスの側で組み直すコードが要る。`_git_identity` が設定する `XDG_CONFIG_HOME` も渡す。
- 書き換えが大きくなるか確認が弱くなるなら、マーカーを付けてこの 1 件だけ並列の外で流す。その場合は `auto-refactor-tests` に 2 つ目の手順を足し、`run_workspace_tests.py` は 1 メンバー 1 回のままにする。
- `test_samples.py` の module スコープのキャッシュはワーカーごとに作り直される。手元の 121 秒は、その分を含む。
- ゲートも内部で 4 並列に動くので、CI では手元の 3 倍ほど速くならないおそれがある。 CPU の取り合いで制限時間に当たるテストが出るかもしれない。3 回続けて通ることを確かめる。

### 依存の追加

- 公開から 7 日の待機期間は、ルートの `exclude-newer` に任せる。`uv lock --upgrade` は使わない。
- コミット時の `uv lock` ジョブは、メンバーの `pyproject.toml` の変更では動かない。手元で `uv lock` を実行し、`uv.lock` も一緒にステージする。差分が `pytest-xdist` とその依存だけであることを見る。

### 制限時間

「普段の最大の 3 倍、最低 10 分」から次の値にする。

| ワークフロー             | ジョブと値（分）                                                            |
| ------------------------ | --------------------------------------------------------------------------- |
| `umbrella-check.yml`     | `check` 10、`workspace-tests` 15、`auto-refactor-tests` 15、`npminspect` 10 |
| `skill-site.yml`         | `check-secrets` 10、`verify` 10、`deploy` 15                                |
| `openrouter-site.yml`    | `build` 15                                                                  |
| `tools-site.yml`         | `build` 10、`deploy` 10                                                     |
| `codex-issue-triage.yml` | `codex` 30、`post_feedback` 10                                              |
| `pr-agent.yml`           | `pr_agent_job` 30                                                           |
| `tool-release.yml`       | `discover` 10、`release` 10                                                 |

- `codex` と `pr_agent_job` は成功した実行が残っておらず測れないので、余裕を見て 30 分にする。
- `gaw-issue-triage.lock.yml` と `agentics-maintenance.yml` は生成物なので触らない。
- `tool-release.yml` はサブモジュールの中にある。`tools` で先にコミットし、アンブレラでポインタを更新する。

### 完了の条件

- PR の CI で、全チェックが 5 分以内に終わる。3 回分の時間を見る（push のたびに動く分を数え、足りなければ `gh run rerun`）。
- `auto-refactor-tests` で動いた件数が、同じコミットを順次に流したときと同じ。
- 5 分に届かなければ、`auto-refactor-tests` をファイル単位で 2 ジョブに分ける。このとき同じメンバーの時間が 2 つのログに分かれるので、Step 3 の上限はジョブごとに見て、Step 5 の集計では合算する。必須チェックの名前（Step 4）も増える。それでも届かないときだけ、関係する変更があるときに限る案をユーザーに相談する。

## ルール更新ポイント

- `ci-policy.md`: 別ジョブに分けたメンバーの一覧の置き場所と、分けるときの手順。制限時間の決め方（普段の最大の 3 倍、最低 10 分）
- `tool-conventions.md`: CI のジョブの説明（全メンバーを 1 ジョブで流す、という記述）を直す

## CI で測った結果

2026-12-25 に、PR [#36](https://github.com/fdshg693/AI/pull/36) の同じコミットで 4 回測った。2 回は PR の実行、2 回は手動起動（`workflow_dispatch`）。

| 回        | `auto-refactor` のテスト | `auto-refactor-tests` | `workspace-tests` | `check` | `npminspect` |
| --------- | ------------------------ | --------------------- | ----------------- | ------- | ------------ |
| 1（PR）   | 221 秒                   | 257 秒                | 143 秒            | 52 秒   | 72 秒        |
| 2（手動） | 162 秒                   | 192 秒                | 151 秒            | 45 秒   | 67 秒        |
| 3（PR）   | 202 秒                   | 236 秒                | 186 秒            | 50 秒   | 74 秒        |
| 4（手動） | 139 秒                   | 164 秒                | 152 秒            | 48 秒   | 101 秒       |

- 4 回とも、`umbrella-check.yml` の全ジョブが 5 分以内に成功した。1 回目の PR では、ほかのワークフローも 36 秒以内に終わった。ファイル単位で 2 ジョブに分ける必要は無い。
- `auto-refactor-tests` は毎回 174 件で、手元で同じコミットから集めた件数と同じ。
- 例外の上限は、仮の 180 秒から 260 秒に直した。平均 181 秒の約 1.4 倍。準備に約 35 秒かかるので、260 秒を超えるとジョブが 5 分に収まらなくなる。

## 作業単位

- [x] `pytest-xdist` を足し、`os.fork` を使うテストを直して、4 並列で全件通す
- [x] `run_workspace_tests.py` に除外と並列数を足し、`umbrella-check.yml` に `auto-refactor-tests` を作る（テストと文書を含む）
- [x] アンブレラのワークフローに `timeout-minutes` を付け、決め方を `ci-policy.md` に書く
- [x] `tool-release.yml` に `timeout-minutes` を付ける（`tools` でコミットし、ポインタを更新）
- [x] PR の CI で時間を確かめ、結果をこのファイルに書く。Step 3 の例外の上限が仮の値なら、実測に合わせて直す

## 進め方

- **実行主体**: メインエージェント。最後の項目は push と PR の指示を受けてから行う。
