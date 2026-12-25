---
type: Design Decision
title: CI の方針（テストをいつ・どこで動かすか）
description: "Explains which tests run when and where in this repository: the time targets (all PR checks within 5 minutes, about 60 seconds per workspace member), what to do in which order when a test suite gets too slow (make it lighter, split it into a parallel job, run it only on related changes, and only as a last resort move it to main or nightly), why every workspace member is tested in the umbrella's CI and not in the submodules, why the same tests run again on pushes to main, and what to check when adding a workspace member or a CI job. Use when a test suite or a PR check becomes slow, when adding a workspace member, a test suite or a CI job, or when deciding whether a test belongs in PR CI, a submodule, main or a nightly run."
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
2. **別ジョブにして並列にする。** ジョブを分けると checkout や依存の準備がもう 1 回かかるので、短いメンバーは分けない。
3. **関係する変更があるときだけ動かす。** 依存先の変更を条件から漏らすと、壊れたことに気づけない。
4. **`main` や夜間だけで動かす。** マージする前に気づけなくなるので、最後の手段にする。

## どこで動かすか

**uv workspace のメンバーのテストは、アンブレラの CI で動かす。** サブモジュールの CI には置かない。uv workspace の定義と `uv.lock` はアンブレラにあり、サブモジュール単独では同じ環境を作れないため。

そのため、サブモジュールの PR ではテストが動かず、壊れていてもアンブレラの PR まで分からない。サブモジュールの PR をマージする前に、変更したメンバーのテストを手元で流す（[branch-and-pr-workflow の「mainへのPR手順」](./branch-and-pr-workflow.md#mainへのpr手順)）。

**`main` への push でも、PR と同じテストを流す。** 複数の端末の作業ブランチが別々にマージされるので、それぞれの PR で通っていても、合わせた `main` で通るとは限らない。

## メンバーやジョブを足すとき

1. 手元で時間を測る。次のコマンドは、メンバーごとに結果と秒数を出す。

   ```sh
   just --justfile maintenance/scripts/justfile workspace-test <メンバーのパス>
   ```

2. PR を出したら、CI での時間も `workspace-tests` ジョブのログで見る。手元と CI では速さが違う。
3. 目標を超えるなら、[目標を超えたとき](#目標を超えたとき)の順で扱う。
4. テストが端末の設定に頼っていないことを確かめる（[tool-conventions の「テストの OS 依存」](./tool-conventions.md#テストの-os-依存)）。

## 関連

- [gh-actions-lifecycle](./gh-actions-lifecycle.md) — 各ワークフローの動きと、リリース・デプロイ
- [branch-and-pr-workflow](./branch-and-pr-workflow.md) — サブモジュールとアンブレラの PR の順番
- [tool-conventions](./tool-conventions.md) — どの環境でも通るテストの書き方
- [uv-workspace](./uv-workspace.md) — workspace のメンバーの条件
