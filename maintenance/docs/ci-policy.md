---
type: Design Decision
title: CI の方針（テストをいつ・どこで動かすか）
description: "Explains which tests run when and where in this repository: the time targets (all PR checks within 5 minutes, about 60 seconds per workspace member), what to do when CI warns that a member is over its time limit and when an exception is allowed, what to do when the monthly CI time report opens an issue, what to do in which order when a test suite gets too slow (make it lighter, split it into a parallel job, run it only on related changes, and only as a last resort move it to main or nightly), why every workspace member is tested in the umbrella's CI and not in the submodules, why the same tests run again on pushes to main, which CI jobs are required checks on main and in which order to rename or remove such a job, and what to check when adding a workspace member or a CI job. Use when a test suite or a PR check becomes slow, when CI warns about a member's test time, when adding a workspace member, a test suite or a CI job, when renaming or removing a CI job, or when deciding whether a test belongs in PR CI, a submodule, main or a nightly run."
tags: [repo-wide]
generated: { by: reference_agent/claude-opus-5-6, at: 2026-12-25T00:00:00Z }
status: draft
---

# CI の方針（テストをいつ・どこで動かすか）

テストは、PR のたびに全メンバー分を動かす。遅くなったら、動かす回数を減らす前に、テストを軽くするか並列にする。

ワークフローごとの動きは [gh-actions-lifecycle](./gh-actions-lifecycle.md)、テストの書き方は [tool-conventions の「テストの OS 依存」](./tool-conventions.md#テストの-os-依存)にある。

## 時間の目標

| 対象                               | 目標        |
| ---------------------------------- | ----------- |
| PR の全チェックが終わるまで        | 5 分以内    |
| uv workspace の 1 メンバーのテスト | 60 秒が目安 |

チェックは並列に動くので、PR の待ち時間は最も長いジョブで決まる。`workspace-tests` ジョブはメンバーを 1 つずつ順に流すため、1 メンバーが遅くなると、その分だけ全体が延びる。

## 目標を超えたとき

次の順に試し、足りなければ次へ進む。

1. **テストを軽くする。** 飛び抜けて遅いテスト、繰り返している準備、要らない待ち時間を減らす。どこが遅いかは `uv run pytest --durations=20` で見る。
2. **別ジョブにして並列にする。** ジョブを分けると checkout や依存の準備がもう 1 回かかるので、短いメンバーは分けない。手順は[別ジョブに分けるとき](#別ジョブに分けるとき)。
3. **関係する変更があるときだけ動かす。** 依存先の変更を条件から漏らすと、壊れたことに気づけない。
4. **`main` や夜間だけで動かす。** マージする前に気づけなくなるので、最後の手段にする。

## 時間の警告が出たとき

`workspace-tests` と `auto-refactor-tests` のジョブは、メンバーごとの時間をジョブのサマリーに表で出す。上限を超えたメンバーには警告を付けるが、CI は落とさない。同じテストでも回ごとに最大 3 倍ほど違い、落とすと無関係な PR が止まるため。

1. ほかの回の時間と比べる。1 回だけなら、ランナーの揺れとみて何もしなくてよい。
2. 続けて出るなら、[目標を超えたとき](#目標を超えたとき)の順で縮める。その PR で足したテストが原因なら、その PR で直す。
3. 軽量化も並列化もしたうえで届かないときだけ、例外を足す。

上限と例外は [`ci_budget.py`](../scripts/check/ci_budget.py) の `MEMBER_LIMIT_SECONDS` と `LIMIT_EXCEPTIONS` に置く。例外には次の 3 つを書く。

- `seconds` — 上限の秒数。CI で測った時間の約 1.5 倍にする
- `reason` — これ以上縮められない理由
- `review_by` — 見直し日。過ぎると警告が出るので、もう一度測り、例外を消すか、上限と日付を直す

手元の `workspace-test` でも、上限を超えると `warning:` の行が出る。上限は CI の速さに合わせた値なので、手元だけで超えても直さなくてよい。

## 月次レポートの issue が立ったとき

`ci-time-report.yml` が毎月 1 日に、直近 30 日とその前の 30 日の中央値を比べる。次のどれかがあると、`ci-time` ラベルの issue を立てる（open のものがあれば更新する）。

| issue に書かれること                 | すること                                                                                                                 |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------ |
| PR の全体やメンバーが上限を超えた    | [目標を超えたとき](#目標を超えたとき)の順で縮める。PR の全体なら、最も長いジョブから見る                                 |
| 前の 30 日より遅くなった             | 表で、どのジョブ・メンバーが延びたかを見る。ジョブやテストを意図して足した結果で、上限にも余裕があれば、何もしなくてよい |
| 例外の見直し日を過ぎた               | もう一度測り、例外を消すか、上限と日付を直す（[時間の警告が出たとき](#時間の警告が出たとき)）                            |
| 読めなかったもの（`Not read`）がある | レポートを動かし直す。同じ結果なら、ジョブの名前や、時間を出す行の形式が変わっていないかを見る                           |

対応が済んだら issue を閉じる。直した後も、中央値が下がるまでは古い実行が混ざるので、次の月にまた立つことがある。

手元では `just ci-time-report` で同じレポートを出せる（`gh` のログインが要る）。「遅くなった」とみなす条件は `ci_budget.py` の `SLOWER_RATIO` と `SLOWER_SECONDS` にある。

## 別ジョブに分けるとき

分けたメンバーの一覧は [`maintenance/scripts/check/ci_budget.py`](../scripts/check/ci_budget.py) の `SEPARATE_JOB_MEMBERS` に置く。`workspace-tests` ジョブは、この一覧のメンバーを除いて流す。

1. `SEPARATE_JOB_MEMBERS` にメンバーのパスを足す。
2. `umbrella-check.yml` に、`check.run_workspace_tests <メンバーのパス>` を流すジョブを足す。足し忘れるとどこでも動かなくなるので、`maintenance/scripts/tests/test_run_workspace_tests.py` が確かめる。ジョブの名前は `ci_budget.py` の `MEMBER_TEST_JOBS` にも足す。月次レポートが、メンバーの時間をこの一覧のジョブのログから読むため。
3. ジョブの中でも並列にするなら、メンバーの `dev` に `pytest-xdist` を足し、ジョブで `--workers 4`（標準ランナーの CPU 数）を渡す。`pyproject.toml` の `addopts` には書かない。手元でも、ほかのコマンドから呼ばれたときでも、いつも並列になってしまうため。

並列にするテストでは `os.fork` を使わない。`pytest-xdist` のワーカーはスレッドを持つので、子プロセスが止まることがある。新しい Python プロセスを起動する（例: `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/tests/test_campaign.py` の `test_resume_after_a_kill`）。

## 制限時間

手で書くワークフローの全ジョブに `timeout-minutes` を付ける。付けないと、止まったジョブが GitHub の既定の 6 時間まで動き続ける。

値は、普段の最大の 3 倍にし、最低 10 分とする。速さの目標ではなく、止まったジョブを切るためのもの。測れないジョブ（成功した実行が残っていないものなど）は、余裕を見て 30 分にする。

生成物の `gaw-issue-triage.lock.yml` と `agentics-maintenance.yml` には、手で付けない。

## どこで動かすか

**uv workspace のメンバーのテストは、アンブレラの CI で動かす。** サブモジュールの CI には置かない。uv workspace の定義と `uv.lock` はアンブレラにあり、サブモジュール単独では同じ環境を作れないため。

そのため、サブモジュールの PR ではテストが動かず、壊れていてもアンブレラの PR まで分からない。サブモジュールの PR をマージする前に、変更したメンバーのテストを手元で流す（[branch-and-pr-workflow の「mainへのPR手順」](./branch-and-pr-workflow.md#mainへのpr手順)）。

**`main` への push でも、PR と同じテストを流す。** 複数の端末の作業ブランチが別々にマージされるので、それぞれの PR で通っていても、合わせた `main` で通るとは限らない。

## 必須チェック

`main` への PR は、`umbrella-check.yml` の `check`・`workspace-tests`・`auto-refactor-tests`・`npminspect` が通らないとマージできない。`repo-kits`（`templates/core/kit-*` を空のリポジトリに、検査の部品 `templates/core/terraform-checks` を既存を模したリポジトリに入れて試す）は、Terraform の provider の配布元の障害で無関係な PR が止まるので必須にしない。失敗したら、マージの前に原因を見る。設定の内容と変え方は [configuring-github スキル](../plugin/skills/configuring-github/SKILL.md#main-の必須チェックruleset)にある。

**必須にするのは、すべての PR で動くジョブだけ。** サイトのワークフローは `paths` で絞っている。`paths` で動かなかったチェックは待ち状態のまま残り、関係の無い PR がマージできなくなる。必須のジョブを「関係する変更があるときだけ」にするなら、ワークフローの `paths` でなくジョブの `if` で飛ばす。`if` で飛んだジョブは成功として扱われる。

ジョブの名前が、そのままチェックの名前になる。順番を間違えると、すべての PR がマージできなくなる。

- **足すとき**: ジョブが `main` に入って 1 回以上通ってから、必須に加える。加える前に CI が終わった open の PR は、push し直して CI を動かす。
- **消すとき**: 先に必須から外し、それからジョブを消す PR をマージする。
- **名前を変えるとき**: 古い名前を必須から外し、変更を `main` に入れ、新しい名前を必須に加える。

「`main` の最新を取り込んでいること」は求めない。複数の端末が並行して PR を出すので、マージのたびに CI の待ちが増えるため。食い違いは、`main` への push で動く CI で見つける。

## メンバーやジョブを足すとき

1. 手元で時間を測る。次のコマンドは、メンバーごとに結果と秒数を出す。

   ```sh
   just --justfile maintenance/scripts/justfile workspace-test <メンバーのパス>
   ```

2. PR を出したら、CI での時間もジョブのサマリーで見る。手元と CI では速さが違う。
3. 目標を超えるなら、[目標を超えたとき](#目標を超えたとき)の順で扱う。
4. テストが端末の設定に頼っていないことを確かめる（[tool-conventions の「テストの OS 依存」](./tool-conventions.md#テストの-os-依存)）。

ジョブを足すときは、必須チェックにするかも決める（[必須チェック](#必須チェック)）。

## 関連

- [gh-actions-lifecycle](./gh-actions-lifecycle.md) — 各ワークフローの動きと、リリース・デプロイ
- [branch-and-pr-workflow](./branch-and-pr-workflow.md) — サブモジュールとアンブレラの PR の順番
- [tool-conventions](./tool-conventions.md) — どの環境でも通るテストの書き方
- [uv-workspace](./uv-workspace.md) — workspace のメンバーの条件
