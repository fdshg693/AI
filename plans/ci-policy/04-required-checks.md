---
type: Plan Step
---

# Step 4: `main` の必須チェック

> [00-overview.md](00-overview.md) の続き。

## やること

アンブレラの `main` に ruleset を設定し、`umbrella-check.yml` の 4 つのジョブが通らないとマージできないようにする。

## 読むべきファイル・推奨Grep

- `maintenance/plugin/skills/configuring-github/SKILL.md` — GitHub の設定を変える手順と、書く場所
- `maintenance/docs/branch-and-pr-workflow.md` — マージの手順とマージ方式
- `main` に直接書き込むワークフローが無いこと: `rg -n "git push|contents: write" .github/workflows`（2026-12-25 の時点では、手書きの分で push するのは `skill-site.yml` のタグだけ）
- 公式の仕様: GitHub Docs の ruleset の REST API と、必須チェックの扱い（`web-lookup` スキルで調べる）

## 触るファイル

- GitHub の設定: アンブレラのリポジトリの ruleset（新規）
- 変更 `maintenance/plugin/skills/configuring-github/SKILL.md` — 内容、確かめるコマンド、回避のしかた（`meta.version` を上げる）
- 変更 `maintenance/docs/ci-policy.md` — どのチェックを必須にするか、ジョブ名を変えるときの順番
- 変更 `maintenance/docs/branch-and-pr-workflow.md` — 落ちているとマージできないこと

## 決定事項・注意点

- **着手の条件**: Step 2 が `main` に入り、`auto-refactor-tests` が `main` で 1 回以上通っている。先に設定すると、どの PR にもこのチェックが付かず、マージできなくなる。
- 設定の前に open の PR を確かめる。Step 2 が `main` に入る前に CI が終わった PR には `auto-refactor-tests` が無いので、push し直して CI を動かす。
- 必須にするのは `check`・`workspace-tests`・`auto-refactor-tests`・`npminspect`。発行元は GitHub Actions に限る。
- 「`main` の最新を取り込んでいること」は求めない。複数の端末が並行して PR を出すので、マージのたびに CI の待ちが増える。食い違いは `main` への push の CI で見つける。
- 管理者は回避できるようにする。GitHub の障害などで CI が動かないときのため。範囲は PR のマージに限る（API の `bypass_mode: pull_request`）。「常に許可」にすると、ふだん使う管理者のアカウントで `main` へ直接 push もできてしまう。
- `gh pr merge` が、管理者だと確認なしに必須チェックを飛ばさないかを確かめる。飛ばすなら、マージの前に `gh pr checks` を見ることを手順書に書く。
- この設定では、チェックの通っていないコミットを `main` へ直接 push することもできなくなる。手順では PR しか使わないので影響しない。
- ジョブの名前がチェックの名前になる。名前を変える・消すときは、先に ruleset から外さないと全 PR が止まる。
- 必須のジョブを後で「関係する変更があるときだけ」にするなら、ワークフローの `paths` でなくジョブの `if` で飛ばす。`paths` で飛んだチェックは待ち状態のまま残り、マージできない。
- サブモジュールのリポジトリには設定しない。テストを動かす CI が無いため。
- 設定の JSON はリポジトリに置かない。内容は `configuring-github` スキルに書き、今の値は `gh api` で読む。

### 確かめ方

- `gh api` で、ruleset が有効で、対象が `main`、必須チェックが 4 つであることを見る。
- 次の PR で、CI が終わる前はマージが止められ、通った後はマージできることを見る。確認のためだけに壊れた PR は作らない。

## ルール更新ポイント

- `configuring-github` スキル: ruleset の節
- `ci-policy.md`・`branch-and-pr-workflow.md`: 必須チェックの扱い。ジョブを足すときに、必須にするか決めること

## 実行中に判明した変更

- `gh pr merge`（v2.95.0 のソース）は、PR の状態が `BLOCKED` なら `--admin` 無しでは止まる。管理者で状態がどう返るかは実際の PR で確かめるまで分からないので、マージの前に `gh pr checks --watch` を見る手順を `branch-and-pr-workflow.md` に書いた。

## 中断メモ

- **済んだこと**: ruleset `main-required-checks`（id 30498559）を作り、有効・対象が `main`・必須チェックが 4 つ・管理者の回避が PR だけであることを `gh api` で確かめた。スキルと文書にも反映した
- **残り**: 実際の PR でのマージの止まり方の確認
- **次にやること**: 次のアンブレラの PR で、CI が終わる前に `gh pr view --json mergeStateStatus` が `BLOCKED` を返し、4 つが通った後に変わることを見る。CI の途中で `gh pr merge` は試さない（管理者の回避で通ると、本当にマージされるため）
- **再開条件**: ユーザーの指示で push し、アンブレラの PR を出す

## 作業単位

- [x] ruleset を設定し、スキルと文書に反映する
- [ ] 実際の PR でマージの止まり方を確かめる

## 進め方

- **実行主体**: メインエージェント。リポジトリの設定を変えるので、適用の直前に内容をユーザーに見せて了承を得る。
