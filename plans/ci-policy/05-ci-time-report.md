---
type: Plan Step
---

# Step 5: 実行時間の定期レポート

> [00-overview.md](00-overview.md) の続き。

## やること

月に 1 回、CI の時間を集計し、上限を超えているか前の期間より悪化していれば、issue を 1 つ立てる（open のものがあれば更新する）。

## 読むべきファイル・推奨Grep

- 同じ形の既存の仕組み
  - `.github/workflows/dependency-refresh.yml`
  - `maintenance/scripts/check/dependency_refresh_report.py` と `tests/test_dependency_refresh_report.py`
  - `maintenance/docs/gh-actions-lifecycle.md` の「定期レポート」
- 上限と、時間の行の読み取り: Step 3 の `ci_budget.py`・`run_workspace_tests.py`

## 触るファイル

- 新規 `maintenance/scripts/check/ci_time_report.py`
- 新規 `maintenance/scripts/tests/test_ci_time_report.py`
- 新規 `.github/workflows/ci-time-report.yml`
- 変更 `maintenance/scripts/check/ci_budget.py` — 悪化と判定する条件
- 変更 `maintenance/scripts/justfile`・`justfile` — 手元で動かすレシピ（`ci-time-report`）
- 変更 `maintenance/scripts/AGENTS.md`
- 変更 `maintenance/docs/ci-policy.md`・`gh-actions-lifecycle.md`

## 決定事項・注意点

### 集計

- 測る単位は、ワークフロー全体・ジョブ・メンバー。前の 2 つは API の開始・終了時刻、メンバーはジョブのログの 1 行から取る。再実行した回に待ち時間が混ざらないよう、開始は `created_at` でなく `run_started_at` を使う。
- 対象は `umbrella-check.yml`・`skill-site.yml`・`openrouter-site.yml`・`tools-site.yml` の成功した実行。PR と `main` への push は分けて集計する。push は配備を含み、時間が違うため。
- 直近 30 日と、その前の 30 日の中央値を比べる。ログは既定で 90 日残るので足りる。どちらかが 5 回未満なら、悪化の判定をしない。
- ログのダウンロードは `umbrella-check.yml` の分だけ。1 期間につき、PR と push それぞれ新しい順に 10 回までにする。1 回につき、テストを流すジョブの数だけログがある。
- 前の期間に無いメンバーやジョブは「新規」と書き、悪化にはしない。`auto-refactor` のように別のジョブへ移ったメンバーも、メンバー名で通して比べる。

### 知らせる条件

- PR のワークフロー全体の中央値が 5 分を超えた。
- メンバーの中央値が、`ci_budget.py` の上限（例外を含む）を超えた。
- 中央値が前の期間の 1.5 倍以上、かつ 30 秒以上延びた。両方を求めるのは、5 秒が 10 秒になっただけで騒がないため。
- 例外の見直し日を過ぎた。
- 情報が取れなかった、または成功した実行があるのにメンバーの時間を 1 行も読めなかった。取れないことが「問題なし」に見えないようにするため。

### ワークフロー

- 毎月 1 日と `workflow_dispatch`。既存の 2 つと同じ日でよい。
- 権限は `contents: read`・`actions: read`・`issues: write`。シークレットは使わない。ラベルは `ci-time`。`timeout-minutes` は 15。
- 必須チェックには入れない。
- `workflow_dispatch` は、ワークフローが `main` に入ってからでないと動かせない。それまでは手元のレシピで、実データから正しく集計できることを確かめる。

## ルール更新ポイント

- `gh-actions-lifecycle.md`: 定期レポートの節に 1 つ足し、「どちらも」などの数に頼った書き方を直す
- `ci-policy.md`: issue が立ったときにすること

## 実行中に判明した変更

- ワークフロー全体の時間は、`run_started_at` から最後のジョブの終了までとした。一部のジョブだけ再実行した回は、全体の時間が分からないので全体の集計から外す。
- 前の期間は、テストのジョブがまだ無い回だけなら「読めなかった」にしない。直近の期間で読めなければ知らせる。
- テストのジョブの名前は `ci_budget.py` の `MEMBER_TEST_JOBS` に置き、`umbrella-check.yml` との一致をテストで確かめる。
- 手元の実データ（2026-12-25、約 30 秒）で、読み取り漏れは 0 件。`umbrella-check.yml` 全体の中央値（PR 34 回で 2 分 24 秒、push 28 回で 2 分 18 秒）は、`gh run list` から別に計算した値と合った。
- 同じ実データで、`umbrella-check.yml` 全体の「悪化」が PR と push の両方に出た（28 秒 → 2 分 24 秒、26 秒 → 2 分 18 秒）。テストのジョブを足したためで、初回の実行では issue が立つ見込み。
- 初回の CI の実行で、ジョブのログが 1 件も読めなかった。新しい `gh` は、色コードを含む応答を `--allow-escape-sequences` なしでは出力しない。古い `gh` にはこのオプションが無いので、`gh api --help` にあるときだけ付ける。

## 作業単位

- [x] 集計スクリプトとレシピ（テストを含む）。手元で実データの集計を確かめる
- [x] ワークフローと文書
- [x] CI の `gh` でログを読めない不具合を直す
- [ ] `main` に入った後、`workflow_dispatch` で 1 回動かして結果を見る

## 中断メモ

- **済んだこと**: PR #37 で `main` に入れ、`workflow_dispatch` で 1 回動かした（run 51824963370、51 秒）。issue #38 は立ったが、メンバーの時間は読めなかった。原因を直し、手元で `gh` 2.95.0 と 2.108.0 の両方で確かめた
- **残り**: 直した版を GitHub 上で動かす
- **次にやること**: `gh workflow run ci-time-report.yml` でもう 1 回動かし、issue #38 が更新され、`Not read` が消えることを見る
- **再開条件**: 修正が `main` に入ること（push と PR はユーザーの指示を待つ）

## 進め方

- **実行主体**: メインエージェント。最後の項目は PR がマージされてから行う。
