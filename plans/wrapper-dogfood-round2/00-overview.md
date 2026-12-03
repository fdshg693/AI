---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-verify-in-prompt.md](01-verify-in-prompt.md) — `--verify` があることをエージェントに伝える
- [x] [02-stop-records.md](02-stop-records.md) — 反復の後に全完了を判定し、prepare で止まった理由を記録する
- [x] [03-show-summary.md](03-show-summary.md) — `runs.py show` に反復ごとの done 数・最終の NEXT.md・検証の要約行を出す
- [x] [04-dogfood-runs.md](04-dogfood-runs.md) — backlog の 2 ネタでドッグフーディングを回し、01〜03 の効果を findings にする

# wrapper ドッグフーディング 2 周目 - 概要

## 要件

- 1 周目の findings（[af0b](../../workflow/wrapper/dogfood/findings/20261202T142934Z-todo_runner-af0b.md)・[0acd](../../workflow/wrapper/dogfood/findings/20261202T143146Z-todo_runner-0acd.md)）から出た、**次のサイクルの評価を楽にする**改善をまとめて入れる（プロンプト 1 件・記録 3 件）。
- 入れた直後に、backlog の「ドッグフーディングで直させるネタ」2 件を実際に回して効果を確かめ、findings と backlog を更新する（改善 → 実行 → findings で 1 周を閉じる）。

## 実装ステップ

1. [01-verify-in-prompt.md](01-verify-in-prompt.md) — システムプロンプトに検証の仕組みを書き、「テストが通ることを確認」タスクを作らせない
2. [02-stop-records.md](02-stop-records.md) — `run_loop` に反復後の完了判定を足し（上限の回の全完了を exit 0 に）、prepare が止めた回に `stop.json` を書いて表に `stop: <reason>` と出す
3. [03-show-summary.md](03-show-summary.md) — 表に DONE 列（新しく done になった数、2 以上で警告）、要約に最終の NEXT.md、VERIFY 列に要約行（どれも既存の記録から読む側で作る）
4. [04-dogfood-runs.md](04-dogfood-runs.md) — `wrapper-dogfood` スキルで 2 実行し、findings・backlog を書く

## 主要な決定事項

| 決定                                                                                                                                                                                                   | 理由                                                                                                                                |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| 1 プランに入れるのは backlog の「findings から」の上位 4 件＋最下位の表示 1 件まで                                                                                                                     | どれも 1 周目の実例があり方式が決まっている。2 周目の記録を読みやすくする効果が直接あるので、次の実行の前にまとめて入れる価値が高い |
| コスト上限（`--max-total-cost-usd`）・`--resume`・振り返りの反復・検証失敗の扱いは入れない                                                                                                             | 設計の判断が要るか、判断材料（findings）がまだ無い。2 周目の findings を見て別プランにする                                          |
| done 数・検証の要約行・最終の NEXT.md は**読む側**（`runs.py`）で既存の記録（before/・after/ の写し、`verify.json` の `tail`）から作り、記録の形式は増やさない（増やすのは Step2 の `stop.json` だけ） | 必要な材料はすでに全反復に残っている。過去の実行にも遡って効く                                                                      |
| 1 反復で複数 done になっても止めない（警告だけ）                                                                                                                                                       | backlog の方針どおり、止めるかは数が溜まってから決める                                                                              |
| backlog の「直させるネタ」は自分で実装せず、Step4 で todo_runner に直させる                                                                                                                            | ドッグフーディングの題材を減らさないため                                                                                            |
| backlog の該当行は各ステップのコミットで「済」に移す（リンク先はコミットのハッシュ）                                                                                                                   | Step4 は課金の確認待ちで遅れうるので、backlog を古くしない                                                                          |

## 変更/新規ファイル一覧

（パスは `workflow/` から。各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `wrapper/dogfood/findings/<run_id>.md`（Step4、実行ごとに 1 つ）

### 変更

- `wrapper/common/verify.py`、`wrapper/common/test_verify.py`
- `wrapper/workflows/todo_runner/`: `todo_runner.py`、`test_todo_runner.py`、`test_output.py`、`AGENTS.md`
- `wrapper/workflows/todo_detail_runner/`: `prompts.py`、`todo_detail_runner.py`、`test_todo_detail_runner.py`、`test_output.py`、`AGENTS.md`
- `wrapper/common/loop.py`、`wrapper/common/test_loop.py`
- `wrapper/common/run_record.py`（docstring のファイル一覧を含む）、`wrapper/common/test_run_record.py`
- `wrapper/runs.py`、`wrapper/test_runs.py`
- `wrapper/AGENTS.md`（「実行記録」節・`--verify` の注意）
- `wrapper/dogfood/backlog.md`
- `.claude/skills/wrapper-dogfood/SKILL.md`、`.claude/skills/wrapper-dogfood/references/task-ideas.md`

## ルール更新ポイント

- 正本は `wrapper/AGENTS.md` の「実行記録」節（実行ディレクトリのファイル表・欠けうるファイル・`none` の行・`runs.py show` の列）。`wrapper/common/AGENTS.md` はファイル一覧だけなので触らない
- Step1: 各ワークフローの `AGENTS.md` の `--verify` の段落、`wrapper/AGENTS.md` の秘密情報の注意（「コマンドと出力」）、スキルの `task-ideas.md` の目標の書き方
- Step2: `wrapper/AGENTS.md` の「実行記録」節に `stop.json` と終わり方、`common/run_record.py` の docstring
- Step3: `wrapper/AGENTS.md` の「実行記録」節に DONE 列・警告・最終の NEXT.md・VERIFY の要約
- Step4: スキルの手順 3 に新しい表示を見る観点。手順の不足が見つかればそこで直す

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO（= 1 コミット）にする。Step1〜3 は互いに独立しているが、Step3 は Step2 と同じ `runs.py` の表を触るので 2 → 3 の順に進める。Step4 は Step1〜3 がメインのチェックアウト（`workflow/`、今は `mac` ブランチ）の HEAD にコミット済みであることが着手条件（worktree は `--base HEAD` から作るため）。`workflow/` はサブモジュールなので、各コミットは committing スキルの 2 段階（アンブレラのポインタ更新）で行う。
