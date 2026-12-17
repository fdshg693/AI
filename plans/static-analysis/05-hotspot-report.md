---
type: Plan Step
status: implementing-done
---

# Step 5: ホットスポットの順位付けとレポート

> [00-overview.md](00-overview.md) の続き。churn の取り方は [01-research-tools.md](01-research-tools.md) で確定済み。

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

- 入力（Step2 で実装済み）: `findings.load_results(out_dir)` で `collectors/*.json` を全部読み、`targets.json` の `skipped_repos`（未 checkout のサブモジュール）と各結果の `error` を「解析しなかったもの」として出す。ruff の関数単位の指摘（C901・PLR09xx）は `symbol` と `line`（関数名の位置）を持つ
- 関数単位の値（Step3 で実装済み）: `analysis.collectors.lizard.load_functions(out_dir)` が `temp/static-analysis/functions.json`（全関数の path・name・start・end・nloc・ccn・cognitive・params。Python と TS/JS）を返す。lizard の指摘（認知的複雑度 15 超）は閾値超えだけなので、スコアはこちらから計算する
- jscpd は 1 clone を両側の 2 件の指摘にしている（根拠の列で件数を数えるときは 2 倍になる）。スキル間の複製は `category: intentional-copy` で、ホットスポットの根拠には出さず、カテゴリ別の一覧の末尾に分けて出す
- knip（Step4 で実装済み）の指摘は `collectors/knip.json`。未使用ファイルは `line: None`、export・依存は `symbol` に名前。依存の指摘は `package.json` に付く。`tools/llm/aim2/src/providers/*` の default export は実行時に名前で読まれている可能性があり、`message` の末尾に「check before removing」を付けている。レポートでは「要確認」として出す
- レポートの構成案: 概要（リポジトリ・collector ごとの件数、解析しなかったもの）→ ホットスポット上位 N 件（ファイル・関数、スコアと根拠の指摘）→ カテゴリ別（複雑度・未使用・重複・依存）の一覧
- 履歴の合算: アンブレラも全サブモジュールも 2026-11-10 の「import existing working tree」から始まり、それ以前の履歴は無い。分離前（11-10〜12）のアンブレラのパスと今のサブモジュールのパスは同じなので、各リポジトリの `git -c core.quotePath=false log --no-merges --numstat -M` を、サブモジュール側に接頭辞を付けてパスで足すだけでよい（Step1 の試作で 3.7 秒、962 コミット）
- アンブレラの log から gitlink の行（パスがサブモジュールのパスそのもの。Step1 で 387 行）を外す
- 期間: 今は履歴が 5 週間しか無いので既定は全期間にし、`--since` で絞れるようにする。履歴が半年を超えたら既定を直近 6 か月に変える（Step6 の文書に書く）
- 再編（`git mv`）: `--follow` は 1 ファイルにしか効かないので使わない。`-M` の rename 行（`--numstat -z` で旧パス・新パスを正確に取る）を新しい順に辿り、旧パスの変更回数を今のパスに寄せる
- 一括コミットは `maintenance/scripts/skill/query/rank_skill_risk.py` の `is_bulk_commit`（件名が `refactor(repo)`・`chore(repo): import` で始まるか、変更ファイル数が 100 超。Step1 で 21 件）と同じ基準で外す。基準は共通化するか、同じ定数を参照する
- スコア（Tornhill の hotspot）: ファイル単位は「変更回数 × そのファイルの関数の認知的複雑度の合計（lizard）」を、それぞれ全体の最大値で割って 0〜1 にしてから掛ける。関数単位は「関数の認知的複雑度 × ファイルの変更回数」。Step3・4 の指摘（未使用・重複・循環・ルール違反）はスコアに足さず、根拠の列として並べる。変更回数は今は最大 14 と小さいので、上位 20 件を見て順位がおかしければ調整する
- 出力の形は `rank_skill_risk.py` に揃える（スコアと根拠の内訳を表と `--json` で出す）
- サブモジュールが浅い clone（CI の `actions/checkout` 既定）だと履歴が無い。履歴が足りないときはレポートにそう書き、churn 無しの順位（複雑度だけ）にフォールバックする
- 前回との差分（増えた・減った指摘）は今回は扱わない。必要になったらゲート化（ratchet）と合わせて別プランにする
- エージェントがそのまま作業に入れるよう、各指摘に `path:line` を付ける

## ルール更新ポイント

- なし（Step6 にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) churn 集計、(2) スコアリング、(3) レポート出力、の 3 項目。最後に全体を流してレポートの上位 20 件を目で見て、明らかにおかしい順位があればスコアを調整する。

## 実行中に判明した変更

- 2026-12-17（Step1）: 「サブモジュール分離前の履歴がアンブレラにある」という前提が誤りだったので履歴の合算の記述を直し、期間・rename・一括コミット・スコア式を確定した。
- 2026-12-17（Step2）: 入力が `collectors/*.json`（`findings.load_results`）と `targets.json` になったことを決定事項に足した。
- 2026-12-17（Step3）: lizard の全関数の値（`functions.json`）と jscpd の指摘の形・`intentional-copy` の扱いを決定事項に足した。
- 2026-12-17（Step4）: knip の指摘の形と、aim2 の providers の「要確認」の印を決定事項に足した。
- 2026-12-17（Step5 完了）: 計画どおり実装。`__main__.py` に `--report-only`・`--since`・`--top`・`--category`・`--category-limit` を足し、一括コミットの判定は `rank_skill_risk.is_bulk_commit` を import して共有した。上位 20 件は目視で妥当だったのでスコア式は変えていない。詳細は [progress/05-implementation-notes.md](progress/05-implementation-notes.md)。
