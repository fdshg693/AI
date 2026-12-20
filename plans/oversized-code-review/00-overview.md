---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-size-collector-and-report.md](01-size-collector-and-report.md) — `just analyze` でファイルとクラスの大きさを測り、レポートに専用の表を出す
- [ ] [02-review-procedure.md](02-review-procedure.md) — 大きいものを読んで判定する手順をスキルに足し、5 件で試す

# 大きすぎるファイル・クラスを見つけて判定する - 概要

## 要件

- `just analyze` のレポートに、大きいファイルと大きいクラスの一覧を、ホットスポットとは別の表で出す。
- [finding-refactor-targets](../../maintenance/plugin/skills/finding-refactor-targets/SKILL.md) に、一覧から選んだものを読んで「分ける・関数だけ直す・そのまま」を決める手順を足す。
- 「そのまま」とした判断と理由を残し、次回に同じものを調べ直さないようにする。
- 見つけたファイル・クラスの分割そのものは、このプランに含めない。

### 背景（2026-12-18 のレポートと同じ対象で計測）

今の順位は「変更回数 × 認知的複雑度」で、複雑な関数はすでに見つけられる。足りないのは次の 3 点。

- ファイルの行数、クラスの行数・メソッド数を測っていない。
- 変更が少ないファイルは、大きくても順位が下がる。テスト以外の 997 ファイルのうち 500 行を超えるものは 32 件で、ホットスポットの上位 20 位に入るのは 10 件。
- スキルの手順は関数を選んで直す流れで、責務が混ざっていないかを読んで確かめる段階が無い。

| 対象                                                                                                 | 大きさ              | 順位 | 変更回数 |
| ---------------------------------------------------------------------------------------------------- | ------------------- | ---: | -------: |
| `skills/plugins/cicd/skills/diagnosing-actions/actions_report.py`                                    | 1198 行・61 関数    |   53 |        1 |
| `agent-compat/logs/agent-logs/agent_logs/adapters/cline.py` の `ClineAdapter`                        | 564 行・13 メソッド |   45 |        1 |
| `skills/plugins/no-code/skills/interactive-learning/scripts/storage.py` の `Store`                   | 499 行・33 メソッド |   68 |        2 |
| `templates/core/practice-review/lint_practice_review.py`                                             | 627 行・37 関数     |  758 |        0 |
| `agent-compat/hooks/agent-tooling/agent_tooling/notify/windows.py`（関数の認知的複雑度は最大でも 7） | 569 行・22 関数     |   74 |        4 |

履歴は 2026-11-10 からしか無いので、変更回数が少なくても安定しているとは言えない。

## 実装ステップ

1. [01-size-collector-and-report.md](01-size-collector-and-report.md) — collector `size` を足し、`report.md`・`report.json` に出す
2. [02-review-procedure.md](02-review-procedure.md) — Step 1 の表を入力にして、判定の手順と記録の場所を決め、実際に 5 件を判定して基準を確かめる

## 主要な決定事項

| 決定                                                                                | 理由                                                                                                                                 |
| ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 新しいスキルやコマンドは作らず、`just analyze` と finding-refactor-targets を広げる | 入口が 2 つになると、どちらを使うか迷う。対象の選び方・除外・変更回数も共有できる                                                    |
| 大きさはホットスポットのスコアに混ぜず、別の表にする                                | 混ぜると今の順位の意味が変わる。変更が少なくて沈むものを見せるのが目的なので、同じ順位に入れても解決しない                           |
| しきい値は、ファイル 500 行超・クラス 300 行以上                                    | 計測時点（2026-12-18）でファイル 32 件、Python のクラス 9 件で、人が読み切れる件数になる。違反の基準ではなく、読む候補を絞るための値 |
| テストは表に出さない                                                                | テストは場合の列挙で長くなりやすく、責務の混在とは別の問題                                                                           |
| クラスを測るのは Python だけにし、TS/JS はファイルの行数だけを見る                  | Python は標準の `ast` で済む。TS/JS には構文解析の依存が要り、500 行超も 2 ファイルしかない                                          |
| lefthook・CI のゲートにはしない                                                     | [static-analysis](../../maintenance/docs/static-analysis.md) の方針どおり。大きいだけでは直す理由にならない                          |

## 変更/新規ファイル一覧

### 新規

- `maintenance/scripts/analysis/collectors/size.py` — ファイルとクラスの大きさを測る（Step 1）
- `maintenance/scripts/tests/test_analysis_collectors_size.py` — そのテスト（Step 1）

### 変更

- `maintenance/scripts/analysis/collectors/__init__.py` — collector の登録（Step 1）
- `maintenance/scripts/analysis/findings.py` — カテゴリ `size` の追加（Step 1）
- `maintenance/scripts/analysis/report.py` — 表と JSON の追加（Step 1）
- `maintenance/scripts/analysis/__main__.py` — `--category`・`--category-limit` のヘルプ（Step 1）
- `maintenance/scripts/tests/test_analysis_score.py` — レポートのテスト（Step 1）
- `maintenance/scripts/AGENTS.md` — `analysis/` の説明（Step 1）
- `maintenance/docs/static-analysis.md` — 測るもの・表の読み方（Step 1）、判定の記録（Step 2）
- `maintenance/docs/index.md` — 上の frontmatter から pre-commit が再生成する（手編集しない）
- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md` — 判定の手順（Step 2）
- `maintenance/plugin/skills/exploring-this-repo/SKILL.md` — `just analyze` の案内（Step 2）

## ルール更新ポイント

- `maintenance/scripts/AGENTS.md`（Step 1）、`maintenance/docs/static-analysis.md`（Step 1・2）。新しいルールファイルは作らない。
- すべてアンブレラのファイルなので、サブモジュールのコミットは要らない。

## 進め方

- **実行主体**: メインのエージェントが Step 1 → 2 の順に進める。
- **TODO化**: 1 ステップ = 1 コミット。
- **着手前**: [plan-writing.md](../guides/plan-writing.md#プランレビューサブエージェントに1回依頼する必須) のプランレビューを 1 回受けて指摘を反映し、`status` を `ready` にして `snapshot/` を取る。レビューは 2026-12-20 に受け、指摘を反映した。
