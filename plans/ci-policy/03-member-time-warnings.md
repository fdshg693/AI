---
type: Plan Step
---

# Step 3: メンバーごとの時間の表示と警告

> [00-overview.md](00-overview.md) の続き。

## やること

`run_workspace_tests.py` が、メンバーごとの時間をジョブのサマリーに表で出し、上限を超えたメンバーを警告する。CI は落とさない。

## 読むべきファイル・推奨Grep

- `maintenance/scripts/check/run_workspace_tests.py` と、Step 2 で作った `ci_budget.py`・`test_run_workspace_tests.py`
- 例外に理由と見直し日を持たせる前例: `registry/versions.yaml` の `exceptions` と、`maintenance/scripts/check/check_versions.py` の `review_by` の扱い
- `GITHUB_STEP_SUMMARY` への書き方の前例: `.github/workflows/dependency-refresh.yml`

## 触るファイル

- 変更 `maintenance/scripts/check/ci_budget.py` — 上限と例外
- 変更 `maintenance/scripts/check/run_workspace_tests.py` — サマリーと警告
- 変更 `maintenance/scripts/tests/test_run_workspace_tests.py`
- 変更 `maintenance/scripts/AGENTS.md` — `run_workspace_tests.py` と `ci_budget.py` の説明
- 変更 `maintenance/docs/ci-policy.md` — 警告が出たときにすること、例外の書き方

## 決定事項・注意点

- 上限は 60 秒。例外はメンバーごとに、上限の秒数・理由・見直し日を持つ。最初の例外は `maintenance/auto-refactor` で、値は Step 2 の CI の実測の約 1.5 倍にする（まだ測れていなければ仮に 180 秒とし、Step 2 の最後の作業単位で直す）。
- 警告は `::warning::` と、サマリーの表の印の両方で出す。文面に、メンバー名・時間・上限・`ci-policy.md` の場所を入れる。
- `::warning::` は `::endgroup::` の後に出す。グループの中だと折りたたまれて見えない。
- 警告とサマリーは GitHub Actions の中だけで出す。`GITHUB_STEP_SUMMARY` が無い手元では、サマリーを書かず、警告は普通の 1 行にする。
- テスト自体も CI で動く。`GITHUB_STEP_SUMMARY` と `GITHUB_ACTIONS` をテストで必ず差し替え、本物のサマリーに書かないようにする。
- 時間を出す既存の 1 行（`<メンバー>: ok in 12s`）の形式は変えない。Step 5 が過去のログと同じ読み方で集計する。書式を作る関数と読む正規表現を同じモジュールに置き、往復をテストで固定する。
- 見直し日を過ぎた例外も警告する。無関係な PR を止めないよう、失敗にはしない。
- `tools/skill-tools` は最大 54 秒で、上限に近い。警告が出始めたら、例外を足す前に並列化か軽量化を検討する。

## ルール更新ポイント

- `ci-policy.md`: 警告の読み方と、例外を足す条件

## 実行中に判明した変更

- 書式を作る `Result.line` と読む `parse_line` は `run_workspace_tests.py` に置いた。Step 5 は `parse_line` を使う。過去の CI ログの行（先頭に時刻が付く）も同じ形なので読める。
- 上限は CI の速さに合わせた値なので、手元では超えることがある。`maintenance/scripts` は CI で 8〜12 秒、手元の Mac で約 80 秒。`ci-policy.md` に、手元だけの超過は直さなくてよいと書いた。

## 中断メモ

- **済んだこと**: 実装・テスト・文書。`GITHUB_ACTIONS` と `GITHUB_STEP_SUMMARY` を手元で設定して流し、表と警告が出ることを確かめた
- **残り**: PR の CI での表示の確認。`maintenance/auto-refactor` の例外は仮の 180 秒で、Step 2 の最後の作業単位で実測に合わせて直す
- **次にやること**: Step 2 と同じ PR の CI で、`workspace-tests` と `auto-refactor-tests` のサマリーを見る
- **再開条件**: ユーザーから push と PR の指示がある

## 作業単位

- [x] 上限・例外の定義と、サマリー・警告の出力（テストと文書を含む）
- [ ] PR の CI で、サマリーの表が両方のジョブに出ることを確かめる

## 進め方

- **実行主体**: メインエージェント。CI での表示は Step 2 と同じ PR で確かめてよい。
