---
type: Plan Step
status: planning-breakdown
---

# Step 5: ホットスポットの順位付けとレポート

> [00-overview.md](00-overview.md) の続き。スコアの算出方法は [01-research-tools.md](01-research-tools.md) の churn 調査で確定させる。

## やること

1. アンブレラと各サブモジュールで `git log` を取り、ファイルごとの変更回数（期間指定）を集める。
2. Step2〜4 の指摘と churn を合わせ、ファイル単位・関数単位のスコアを出して並べる。
3. `temp/static-analysis/report.md`（人とエージェントが読む）と `report.json`（機械可読）を書く。

## 読むべきファイル・実行推奨Grep

**リポジトリごとの履歴の取り方を確かめるため（優先度: 高）**

- 読む: `maintenance/scripts/repo_git.py` — サブモジュールの列挙と git の呼び出し方
- 読む: `maintenance/scripts/skill/query/rank_skill_risk.py` — 既存の順位付けの出力の形（揃えられるなら揃える）

## 触るファイル

- 新規: `maintenance/scripts/analysis/churn.py` — リポジトリごとの `git log --numstat` 集計（パスにサブモジュールの接頭辞を付ける）
- 新規: `maintenance/scripts/analysis/score.py` — スコアリング
- 新規: `maintenance/scripts/analysis/report.py` — Markdown・JSON の出力
- 新規: `maintenance/scripts/tests/test_analysis_score.py`、`test_analysis_churn.py`
- 変更: `maintenance/scripts/analysis/__main__.py` — 期間・上位件数・カテゴリ絞り込みの引数

## 決定事項・注意点／落とし穴

- レポートの構成案: 概要（リポジトリ・collector ごとの件数、解析しなかったもの）→ ホットスポット上位 N 件（ファイル・関数、スコアと根拠の指摘）→ カテゴリ別（複雑度・未使用・重複・依存）の一覧
- 履歴の合算: サブモジュールの履歴は 2026-11-10〜12 に始まり、それより前は同じパスでアンブレラの履歴にある。アンブレラの log も今サブモジュールにあるパスを含めて取り、サブモジュールの log と合算する（期間が重ならないので二重計上にならない）。これをしないと「6 か月」の窓が実質 5 週間になる
- アンブレラの log から gitlink（`skills`・`tools` などのポインタ更新）の行を外す（直近 300 コミットのうち 126 件がポインタ更新）
- churn は既定で直近 6 か月など期間を区切る。再編（`git mv`）をまたぐと履歴が切れるので `--follow` 相当が要るか Step1 の結果で決める。再編のコミット・生成物の一括更新・フォーマット一括適用のコミットは churn から外す（コミットメッセージの `chore(repo)` などで判定できるか確認する）
- サブモジュールが浅い clone（CI の `actions/checkout` 既定）だと履歴が無い。履歴が足りないときはレポートにそう書き、churn 無しの順位（複雑度だけ）にフォールバックする
- 前回との差分（増えた・減った指摘）は今回は扱わない。必要になったらゲート化（ratchet）と合わせて別プランにする
- エージェントがそのまま作業に入れるよう、各指摘に `path:line` を付ける

## ルール更新ポイント

- なし（Step6 にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) churn 集計、(2) スコアリング、(3) レポート出力、の 3 項目。最後に全体を流してレポートの上位 20 件を目で見て、明らかにおかしい順位があればスコアを調整する。
