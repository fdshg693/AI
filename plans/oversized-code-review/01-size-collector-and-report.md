---
type: Plan Step
status: implementing-done
---

# Step 1: 大きさの collector とレポートの表

## やること

- collector `size` を足す。`just analyze` の対象（Python・TS/JS）からテストを除き、ファイルの行数と、Python のクラスの行数・メソッド数を測る。
- ファイルは 500 行超、クラスは 300 行以上を、カテゴリ `size` の指摘として返す。
- 測った値はすべて `<out>/sizes.json` に書き、レポートはそこから表を作る（`functions.json` と同じ形）。
- `report.md` のホットスポットの後に「大きいファイル」「大きいクラス」の表を出す。どちらも大きい順。
  - ファイル: 行数・関数の数・認知的複雑度の合計・関数 1 つの最大値・変更回数・ホットスポットの順位・パス
  - クラス: 行数・メソッド数・変更回数・ホットスポットの順位・`path:line` とクラス名
- `report.json` に同じ内容を足す。`--top`・`--category`・`--category-limit` に関係なく、しきい値に掛かった全件を載せる。

## 読むべきファイル・実行推奨Grep

**collector とレポートの作りを確認するため（優先度: 高）**

- 読む: `maintenance/scripts/analysis/collectors/lizard.py` — 指摘の作り方、しきい値の置き方、`functions.json` の書き方
- 読む: `maintenance/scripts/analysis/report.py` — 節の組み立て、`--top`・`--category`・`--category-limit` の効き方
- 読む: `maintenance/scripts/analysis/score.py` — `rank_files` と、指摘が「根拠」に載る条件
- 読む: `maintenance/scripts/analysis/findings.py` — `CATEGORIES` と `Finding`

**影響範囲を確認するため（優先度: 中）**

- Grep: `CATEGORIES|EVIDENCE_EXCLUDED|intentional-copy`（`maintenance/scripts/`） — カテゴリを足したときに扱いを決める場所
- 読む: `maintenance/scripts/tests/test_analysis_score.py` — レポートの既存の期待値

## 触るファイル

- 新規: `maintenance/scripts/analysis/collectors/size.py` — 計測、テストの判定、しきい値
- 新規: `maintenance/scripts/tests/test_analysis_collectors_size.py` — しきい値の境目、テストの除外、入れ子のクラス、構文エラーのファイル
- 変更: `maintenance/scripts/analysis/collectors/__init__.py` — `size` の登録
- 変更: `maintenance/scripts/analysis/findings.py` — カテゴリ `size`
- 変更: `maintenance/scripts/analysis/report.py` — 表と JSON
- 変更: `maintenance/scripts/analysis/__main__.py` — `--category`・`--category-limit` のヘルプ
- 変更: `maintenance/scripts/tests/test_analysis_score.py` — 表の内容と、順位が変わらないこと
- 変更: `maintenance/docs/static-analysis.md` — collector の表、レポートの構成、しきい値の理由、collector の本数、引数の表、frontmatter の `description`
- 変更: `maintenance/scripts/AGENTS.md` — `analysis/` の行の collector の一覧

## 決定事項・注意点／落とし穴

| 決定                                                                                       | 理由                                                                                |
| ------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------- |
| クラスのメソッド数は `Finding` に足さず、`sizes.json` で渡す                               | `Finding` の数値は `value` 1 つ。1 つの collector のために共通の形を変えない        |
| 行数は空行とコメントを含む物理行で数える                                                   | 読む量の目安であり、エディタの表示とも一致する                                      |
| しきい値は `size.py` の定数にし、CLI の引数は増やさない                                    | 一覧を絞るための値で、実行のたびに変えるものではない                                |
| 表の件数は `--category-limit`（既定 40）に従い、超えた分は件数を出す                       | `--top` の既定 20 では、今ある 32 件が途中で切れる                                  |
| `size` は「カテゴリ別」の節には出さず、専用の表だけに出す。`--category` で絞っても表は出す | 同じものが 2 か所に並ぶのを避ける。ホットスポットの表も `--category` では絞られない |
| `size` の指摘はホットスポットの「根拠」には載せる                                          | 上位のファイルが大きいことも分かる。根拠はスコアに足されないので、順位は変わらない  |

- 順位は、スコア 0 のファイルも含む全ファイルの中での順位（背景の表と同じ数え方）。
- ファイルの指摘の `line` は `None` にする。1 にすると、1 行目から始まる関数の根拠に混ざる。
- `jscpd.py` の `SKIP_PATTERNS` にも似たテストの判定があるが、あちらは重複を見ない対象の一覧（`templates/*` も含む）で目的が違うので共有しない。
- `--category size` では「カテゴリ別」の節に、専用の表を見るよう 1 行書く。
- 変更回数と順位は collector ではなく `report.py` で付ける。`--report-only --since ...` のときに取り直されるため。
- `functions.json` が無いとき・関数の無いファイルでは、関数の数・複雑度・順位が無い。空欄にして表は出す（前回の `functions.json` が残っていれば、ほかの表と同じくその値を使う）。
- `size` の結果がまだ無い出力先で `--report-only` を使っても落とさない。`size` の成功した結果と `sizes.json` の両方がそろわなければ計測していないとみなし、そのことを「解析しなかったもの」に書き、「0 件」と区別する。
- 構文エラーのファイルはクラスの計測だけを飛ばし、行数は残す。collector 全体を失敗にしない。
- テストの判定は `tests/`・`__tests__/` の下、`test_*.py`・`*_test.py`・`conftest.py`、`*.test.*`・`*.spec.*`。`tests` を含むだけの名前（`latests.py` など）に当てない。

### 完了の確認

- `maintenance/scripts` のテストが通る。
- `just analyze` の前後で、ホットスポット（ファイル・関数）の順位とスコアが変わらない。解析対象に `analysis/` 自身が入るので、基準の出力を別の `--out` に写し、`--only size --top 0` で作ったレポートと比べて入力を固定する。比べるのは順位・スコアだけで、根拠の列は `size` の分だけ増える。
- 「大きいファイル」「大きいクラス」に、概要の背景の表にある 5 件が出る（`windows.py`・`actions_report.py`・`lint_practice_review.py` はファイル、`ClineAdapter`・`Store` はクラス）。

## ルール更新ポイント

- `maintenance/docs/static-analysis.md`: 測るもの・表の読み方・しきい値の理由（正本）。
- `maintenance/scripts/AGENTS.md`: collector の一覧に `size` を足す。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: collector とテスト → レポートとテスト → 文書の順。1 コミットにまとめる。

## 計画との差分

- 実装は計画どおり。実測はファイル 34 件・クラス 9 件（計画時はファイル 32 件。その後に対象のファイルが増えた分）。
- 検証: `maintenance/scripts` のテストは 271 件成功・1 件スキップ。入力を固定した比較で、ファイル 827 件・関数 4960 件の順位とスコアは変わらず、背景の 5 件はすべて表に出た。
