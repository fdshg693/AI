---
type: Plan
status: implementing-in-progress
steps:
  01-policy-doc: done
  02-split-and-timeouts: in-progress
  03-member-time-warnings: todo
  04-required-checks: todo
  05-ci-time-report: todo
  99-wrap-up: todo
---

# CI の方針と実行時間の監視 実装プラン - 概要

検討の経緯は [rough/01-initial-idea.md](rough/01-initial-idea.md)。

## 要件

- どのテストを、いつ、どこで動かすかの方針を文書にし、新しいテストが遅くなったときに毎回考え直さなくて済むようにする。
- PR の全チェックを 5 分以内に終わらせる（2026-12-25 の時点で約 8 分）。
- CI が通らない PR を、`main` にマージできないようにする（管理者の回避は残す）。
- テストが遅くなったら、原因になった PR と定期レポートの両方で気づけるようにする。

対象外は、配備・リリースと issue・PR の bot の作り替え（`timeout-minutes` を付けるだけ）、`pre-commit` の速さ、サブモジュールへのテスト用 CI の追加。

## 実装ステップ

1. [01-policy-doc.md](01-policy-doc.md) — 方針の文書を作り、関係する文書からつなぐ
2. [02-split-and-timeouts.md](02-split-and-timeouts.md) — `auto-refactor` のテストを別ジョブで並列に流し、全ジョブに制限時間を付ける
3. [03-member-time-warnings.md](03-member-time-warnings.md) — メンバーごとの時間をサマリーに出し、上限を超えたら警告する
4. [04-required-checks.md](04-required-checks.md) — `main` の必須チェックを設定する（Step 2 が `main` に入ってから）
5. [05-ci-time-report.md](05-ci-time-report.md) — 月次で時間を集計し、上限超えと悪化を issue で知らせる
6. [99-wrap-up.md](99-wrap-up.md) — 報告事項と完了記録

## ユーザーへの確認事項と回答

2026-12-25 に確認した。

| 確認したこと                             | 回答                                                                     |
| ---------------------------------------- | ------------------------------------------------------------------------ |
| PR の CI の目標時間                      | 全チェックが 5 分以内                                                    |
| 遅いテストをいつ動かすか                 | 毎回、並列で動かす。届かないものだけ、変更があるときに限る方法を検討する |
| サブモジュールの PR をマージする前の検査 | 変更したメンバーのテストを手元で流す。CI は増やさない                    |
| CI が落ちている PR のマージ              | `umbrella-check` のジョブを必須チェックにする。管理者の回避は残す        |

## 測った結果

2026-12-25 に、CI のログ（12-22 以降の 10 回分）と手元の Mac で測った。

| 項目                                     | 結果                                                                                                                      |
| ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `auto-refactor`（CI、順次）              | 230〜308 秒（4 回）                                                                                                       |
| `auto-refactor` 以外の合計（CI）         | 中央値で約 2 分、長い回は約 2 分 45 秒。最も長い `tools/skill-tools` は 18〜54 秒で、回ごとの差も大きい。ほかは 20 秒以下 |
| ジョブの準備（checkout・uv・Node・依存） | 約 30 秒。依存のインストールは 8 秒なので、キャッシュの改善はしない                                                       |
| `auto-refactor` の内訳（手元、174 件）   | 本体 296 秒、準備 61 秒。`test_campaign.py` 178 秒、`test_samples.py` 110 秒。最長の 1 件は 20 秒                         |
| `pytest-xdist` で 4 並列（手元）         | 361 秒 → 121 秒。174 件すべて成功。`os.fork` を使う 1 件にデッドロックの警告が出た                                        |

重さはクローンの準備でなくテスト本体にあり、飛び抜けて遅い 1 件も無い。そのため、軽量化でなく並列化で縮める。

## 主要な決定事項

| 決定                                                                             | 理由                                                                                                                                       |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| `auto-refactor` だけを別ジョブにし、その中を `pytest-xdist` で並列にする         | 同じジョブに残すと、並列にしても 4 分を超える見込みで余裕が無い。ほかのメンバーは短く、分けると準備の 30 秒のほうが高くつく                |
| 並列数は CI と手元のコマンドから渡し、`pyproject.toml` の `addopts` には書かない | `auto-refactor` は自分のクローンの中でもテストを動かす。既定で並列にすると、その計測に影響する                                             |
| 1 メンバーの上限は 60 秒。超えても CI は落とさず警告する                         | 同じテストでも回ごとに最大 3 倍違い、落とすと無関係な PR が止まる                                                                          |
| 上限と例外は `maintenance/scripts/check/ci_budget.py` の定数に置く               | 読むのは `maintenance/scripts` の 2 つのスクリプトだけ。`registry/` の yaml を増やすほどの量ではない                                       |
| 時間の履歴は保存せず、CI のログから読む                                          | メンバーごとの時間は、すでに 1 行ずつログに出ている。JSON の出力や成果物を足さずに、過去の分も集計できる                                   |
| `main` への push でも同じテストを流し続ける                                      | 複数の端末のブランチが別々にマージされ、PR のときと中身が変わりうる。必須チェックで「`main` の最新を取り込み済み」を求めない代わりにもなる |
| 必須チェックは `umbrella-check.yml` のジョブだけ                                 | ほかのサイトのワークフローは `paths` で絞っている。動かなかったチェックを必須にすると、PR が待ち続けてマージできない                       |

## 変更/新規ファイル一覧

### 新規

- `maintenance/docs/ci-policy.md`
- `maintenance/scripts/check/ci_budget.py`
- `maintenance/scripts/check/ci_time_report.py`
- `maintenance/scripts/tests/test_run_workspace_tests.py`・`test_ci_time_report.py`
- `.github/workflows/ci-time-report.yml`

### 変更

- `.github/workflows/umbrella-check.yml`・`skill-site.yml`・`openrouter-site.yml`・`tools-site.yml`・`codex-issue-triage.yml`・`pr-agent.yml`
- `tools/.github/workflows/tool-release.yml`（サブモジュール）
- `maintenance/scripts/check/run_workspace_tests.py`、`maintenance/scripts/justfile`、`justfile`、`maintenance/scripts/AGENTS.md`
- `maintenance/auto-refactor/pyproject.toml`、`maintenance/auto-refactor/README.md`、`maintenance/auto-refactor/tests/test_campaign.py`、`uv.lock`
- `maintenance/docs/` の `branch-and-pr-workflow.md`・`gh-actions-lifecycle.md`・`tool-conventions.md`・`index.md`（生成）
- `maintenance/plugin/skills/` の `meta/SKILL.md`・`configuring-github/SKILL.md`

GitHub の設定では、アンブレラのリポジトリに ruleset を 1 つ足す。

## ルール更新ポイント

- `maintenance/docs/ci-policy.md`（Step 1 で新規、以降の各ステップで追記）: CI の方針の正本
- `branch-and-pr-workflow.md`（Step 1・4）: マージ前に手元で流すテストと、必須チェック
- `tool-conventions.md`（Step 1）: 端末の設定に頼らないテスト
- `configuring-github` スキル（Step 4）: ruleset の内容と確かめ方
- `gh-actions-lifecycle.md`（Step 5）: 定期レポート

## 進め方

- **実行主体**: メインエージェントが `steps` の順に進める。
- Step 2・3・5 の CI での確認と、Step 4 の着手には push と PR が要る。push はユーザーの指示を待ち、待つ間はそのステップを `paused` にする。Step 3 は Step 2 の CI の確認を待たずに進めてよく、同じ PR にまとめられる。
