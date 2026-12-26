---
type: Design Decision
title: 静的解析によるリファクタ候補のホットスポット
description: Explains how `just analyze` finds refactoring candidates across the umbrella and every submodule — which tools it runs and why (ruff analysis profile, lizard, vulture, jscpd, grimp import cycles, knip, and a size collector for long files and classes), how targets come from `git ls-files` with path exclusions, how findings are ranked as hotspots (git change count x cognitive complexity), why large files and classes are listed in separate tables and which ones were reviewed and left as they are, how to read temp/static-analysis/report.md and report.json, how to add exclusions or vulture whitelist entries, and why it is a report rather than a lefthook/CI gate. Use when looking for what to refactor next, looking for oversized files or classes, checking or recording why a large one is left unsplit, reading or re-generating the static-analysis report, adding or tuning a collector, or when a finding looks like a false positive.
tags: [maintenance, repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-12-17T00:00:00Z }
status: draft
---

# 静的解析によるリファクタ候補のホットスポット

アンブレラと全サブモジュールの Python・TS/JS に静的解析をかけ、「よく変更される × 複雑」なファイル・関数から順に並べたレポートを作る。どこから直すかを決めるための一覧で、コミットや CI を止めるゲートではない。

```text
just analyze                      # collector 7 本＋レポート（約 30 秒）
just analyze --report-only --top 50   # collector を回さず、レポートだけ作り直す
```

実装は [maintenance/scripts/analysis/](../scripts/analysis/)（責務は [maintenance/scripts/AGENTS.md](../scripts/AGENTS.md)）。リファクタに着手するまでの流れは [finding-refactor-targets](../plugin/skills/finding-refactor-targets/SKILL.md) スキル。選んだ場所は手で直すか、[自動リファクタ](./auto-refactor.md)に渡す。

## 何を使って何を見るか

| collector | ツール                        | 見るもの                                                                                                              | カテゴリ                                                        |
| --------- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------- |
| `ruff`    | ruff（解析用プロファイル）    | 分岐・文・引数の多すぎ（C901・PLR09xx）、bugbear・simplify・perflint                                                  | complexity・bug-risk・simplification・performance・unused・lint |
| `lizard`  | lizard                        | Python・TS/JS の関数ごとの認知的複雑度・CCN・NLOC。認知的複雑度 15 超を指摘にする                                     | complexity                                                      |
| `vulture` | vulture（Python API で 1 回） | 未使用の関数・変数・import（確信度 60 以上）                                                                          | unused                                                          |
| `jscpd`   | jscpd                         | 100 トークン以上のコピペ。配布の単位が違うファイル同士の重複は `intentional-copy` に分ける                            | duplication・intentional-copy                                   |
| `imports` | grimp                         | uv workspace メンバーのパッケージ内の import 循環                                                                     | dependency                                                      |
| `knip`    | knip                          | TS/JS パッケージの未使用ファイル・export・依存                                                                        | unused                                                          |
| `size`    | 標準の `ast`                  | テスト以外のファイルの行数と、Python のクラスの行数・メソッド数。ファイルは 500 行超、クラスは 300 行以上を指摘にする | size                                                            |

- 型検査（ty・mypy・pyright）は入れていない。注釈がそろっていないので、件数の多さが型注釈の不足しか示さないため。
- ruff の解析用プロファイルは [ruff-analysis.toml](../scripts/analysis/ruff-analysis.toml)。ルートの `pyproject.toml` を `extend` して `--config` で渡すので、普段の `ruff check`・`just py-lint`・pre-commit の結果は変わらない。
- Python のツールはルートの `pyproject.toml` の `analysis` dependency group、Node のツール（jscpd・knip）はルートの `package.json` の devDependencies で版を固定している。`just analyze` は `uv run --frozen --group analysis` で動くので、`uv sync` 直後の初回は group の導入で遅くなる。
- 外部ツールにはファイル一覧を argv で渡さない（Windows のコマンドライン上限を超える）。一覧ファイル・設定ファイル・Python API で渡す。

## 対象と除外

- 対象は全リポジトリの `git ls-files --recurse-submodules` から拡張子で選ぶ。ファイルシステムを走査しないので、Junction・`node_modules`・gitignore 済みの生成コピー（`.cline/skills/` など）は最初から入らない。
- **index に無いファイルは解析されない。** 新しく作ったファイルを見たいときは `git add` してから流す。checkout されていないサブモジュールは「解析しなかったもの」に出る。
- 追跡されている生成物・意図的な複製は [targets.py](../scripts/analysis/targets.py) の `EXCLUDE_PATTERNS` と `PLAN_SCRIPT_GLOBS` で外す（agent-tooling の `hooks/generated/`、`.claude/workflows/`、アンブレラと各サブモジュールの `plans/*/rough/`、`templates/starter/`）。足すのは「手で直さないファイル」だけにする。複雑だから・指摘が多いから外す、はしない。
- knip はパッケージ（`package.json`）単位で動く。パッケージに属さない TS/JS（スキルのスクリプトなど）は knip の対象外で、lizard・jscpd だけが見る。knip の設定はパッケージに置かず [ts-config/](../scripts/analysis/ts-config/) から渡す。

## 誤検知の扱い

- vulture: フレームワーク・標準ライブラリが名前で呼ぶもの（`do_*`・`visit_*`・pytest の hook など）は [collectors/vulture.py](../scripts/analysis/collectors/vulture.py) の名前・デコレータの一覧で無視する。個別の誤検知は [whitelist/](../scripts/analysis/whitelist/) に名前を書く（出どころのパスをコメントに残す）。コードに `# noqa` を足して黙らせない。
  - どちらに書くか: 名前だけで「フレームワーク・標準ライブラリが呼ぶ」と分かるものは無視の一覧。このリポジトリの中の事情を知らないと判断できないものは whitelist で、理由ごとにファイルを分ける（`signatures.py` = 上書き・コールバックで決まっている引数、`declared_names.py` = データの形を表すフィールド・ライブラリの公開 API・テストデータの名前）。どちらも名前だけで照合し、全リポジトリの同名のものが消えるので、ありふれた名前は足す前に他で使っていないか確かめる。
- knip の unused-export の多くは「同じファイルの中だけで使っている」もので、定義は消さずに `export` だけを外す。定義ごと消すのは、ファイルの中でも使っていないときだけ。
- ruff の F401 が `if TYPE_CHECKING:` の中の再 export（`__getattr__` で公開する名前）に出たら、消さずに `from x import Y as Y` と書いて再 export だと示す。
- vulture と knip の指摘は「消してよい」ではなく「要確認」。動的な呼び出し・エントリポイント・テストからの使用を確かめてから消す。
- `intentional-copy` は単体で配布できるようにするための複製で、直す対象ではない。配布の単位は、スキル 1 つ、自分の `pyproject.toml`／`package.json` を持つパッケージ 1 つ（ルートのものは数えない）、Kilo のプラグインの `.ts` 1 ファイル。単位が違うファイル同士と、スキルとその外のファイルの重複をこれに分ける（判定は [collectors/jscpd.py](../scripts/analysis/collectors/jscpd.py) の `is_intentional_copy`）。パッケージをまたぐ重複を共通パッケージにまとめるかは、依存を足して単体インストールを変える判断なので、件数ではなく必要になったときにユーザーと決める。レポートの末尾に置き、ホットスポットの根拠にも数えない。
- 次の指摘は、調べたうえで残している。レポートに出続けるが直さない。
  - ruff の B023（`tools/skill-tools/skill_tools/workflows/__init__.py` の `add_skill`）: 誤検知。定義した反復の中でしか呼ばない再帰関数。
  - ruff の SIM115（`workflow/automation` の `NamedTemporaryFile(delete=False)`）: `with` に変えると、書き込みに失敗したとき一時ファイルを消す `finally` との順序が変わる。
  - ruff の SIM115（`pyinspect` の `cache.py`、`awsdocs`・`gdevdocs`・`mslearn` の `output.py` のロックファイル）: `finally` でロックを外してから閉じる作りで、`with` にしても得が無い。
  - jscpd の duplication（todo_runner と todo_detail_runner の `run()` の引数、tav-cli の `main()` の出だし）: 前者は公開の引数の並びで、消すには引数のまとめ方を変える必要がある。後者は短すぎて共通化の得が無い。

## 大きさの測り方

複雑度だけでは、単純な関数が並んだ長いファイルは見つからない。変更の少ないファイルは、大きくてもホットスポットの順位が下がる。そこで `size` は大きさだけを測り、順位とは別の表に出す。

- 行数は空行とコメントを含む物理行。クラスは `class` の行から末尾までで、入れ子のクラスは外側の行数にも入り、単独でも測る。メソッド数はクラス直下の関数だけを数える。
- しきい値（[collectors/size.py](../scripts/analysis/collectors/size.py) の定数）は、読む候補を人が読み切れる件数に絞るための値で、違反の基準ではない。導入時点でファイル 34 件、クラス 9 件。超えているだけでは直す理由にならない。
- テスト（`tests/`・`__tests__/` の下、`test_*.py`・`*_test.py`・`conftest.py`・`*.test.*`・`*.spec.*`）は測らない。場合の列挙で長くなりやすく、責務が混ざっているかとは別の問題のため。
- TS/JS はファイルの行数だけを測る。クラスを測るには構文解析の依存が要り、500 行を超えるファイルも少ない。
- 構文エラーのファイルはクラスを測らず、行数だけを残す。

### 大きくてもそのままにするもの

読んだうえで分けないと決めたものを残し、次に同じものを調べ直さないようにする。判定の手順は [finding-refactor-targets](../plugin/skills/finding-refactor-targets/SKILL.md) の「大きいファイル・クラスを読んで判定する」。

- 書くのは「そのまま」だけ。対象・判定日・そのときの行数（クラスはクラスの行数）・理由を 1 行で書く。「分ける」はプランに残る。「関数だけ直す」は、直した後もしきい値を超えていればここに書く。
- 記録してもレポートからは消えない。行数が記録の 1.25 倍以上に増えたら判定し直し、行を書き換える。分けた・消えた・しきい値を下回ったら行を消す。

| 対象                                                                               | 判定日     | 行数 | 理由                                                                                                                                                                                                     |
| ---------------------------------------------------------------------------------- | ---------- | ---: | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `skills/plugins/no-code/skills/interactive-learning/scripts/storage.py` の `Store` | 2026-12-20 |  499 | 役割は教材と学習の進み具合の保存 1 つ。状態は DB のパスだけで、ごみ箱・検索・回答のどれも同じトランザクションと行の取得を使う。`search_materials` は絞り込み条件が平らに並ぶだけ                         |
| `templates/core/practice-review/lint_practice_review.py`                           | 2026-12-20 |  627 | 検査と、`practice.py` も使う状態・索引の規則を持つが、両者がずれないよう同じファイルに置く設計。フォルダごとコピーして使い、`guides/formats.md` もこのファイルの定数と同期する                           |
| `agent-compat/hooks/agent-tooling/agent_tooling/notify/windows.py`                 | 2026-12-20 |  569 | 役割は Windows の通知 1 つで、OS ごとに 1 ファイルの構成。フックの成果物に 1 つの名前空間でインライン化される。複雑な関数は無く、Win32 の宣言と窓の組み立てで長い                                        |
| `skills/plugins/cicd/skills/diagnosing-actions/actions_report.py`                  | 2026-12-20 | 1197 | 役割は失敗した Actions の報告 1 つで、取得 → 整形 → 出力の段階が順に並ぶ。複雑だった `classify_rollup` は小さくした。残る `split_markdown`（20）と `render_job_markdown`（18）はしきい値を少し超えるだけ |
| `agent-compat/hooks/agent-hook-kit/agent_hook_kit/build/inliner.py`                | 2026-12-26 |  537 | 役割は 1 モジュールのインライン化 1 つ。import の解決・衝突の検査・組み立てが同じ構文木の判定を使う。個々の関数は場合分けが平らに並ぶだけ                                                                |
| `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py`         | 2026-12-21 |  713 | スキルに同梱し、`python <path>` で直接起動する 1 ファイルのスクリプト。`run_target` は段階ごとの関数に分けた。取得 → 比較 → 基準の更新 → 束と索引 → 表示が順に並ぶだけ                                   |
| `workflow/agentflow-workflows/src/agentflow_workflows/runs.py`                     | 2026-12-21 |  650 | 役割は実行記録の表示 1 つ。コアごとに違う記録の読み方は `core_views.py` に分けた。一覧・実行・反復の表示の関数が順に並び、どれも複雑度はしきい値以下                                                     |
| `workflow/agentflow/src/agentflow/cores/agy/core.py`                               | 2026-12-21 |  629 | コア 1 つを `core.py` 1 ファイルに置く、ほかのコアと同じ構成。`_process_event`・`to_result` はイベント・段階ごとの関数に分けた（分けた分だけ 558 行から増えた）。残る `run` もしきい値以下               |

## スコアとレポート

出力は gitignore 済みの `temp/static-analysis/`。`report.md` が人とエージェント向け、`report.json` に全指摘がある。大きさの全件は `large_files`・`large_classes`（計測していなければ `null`）で、`--top`・`--category` では減らない。

- **ファイルのスコア** = (変更回数 ÷ 最大の変更回数) × (認知的複雑度の合計 ÷ 最大の合計)。0〜1。合計は lizard が返したそのファイルの関数の値。
- **関数のスコア** = 認知的複雑度 × そのファイルの変更回数。
- 変更回数は全リポジトリの `git log` から数える。rename は今のパスに寄せ、一括コミット（`refactor(repo)` など。判定は [rank_skill_risk.py](../scripts/skill/query/rank_skill_risk.py) の `is_bulk_commit`）は数えない。コード以外のファイル（`.md`・`.yaml`）も数えるが、スコアは lizard が関数を返すファイルにしか付かないので順位には影響しない。
- 各 collector の指摘は**スコアに足さない**。ホットスポットの「根拠」列として並べる。ツールごとに件数の出方が違い、足すと指摘の多いツールが順位を決めてしまうため。
- 浅い clone などで履歴が取れないリポジトリがあると、全体を認知的複雑度だけの順位にし、そのことを「解析しなかったもの」に書く。
- 履歴は 2026-11-10 から始まっていて、既定は全期間。履歴が半年を超えたら既定の期間を直近 6 か月にする予定。それまでは `--since` で絞る。

`report.md` の構成:

1. **概要** — 対象の件数、履歴、collector ごとの件数とカテゴリ、「解析しなかったもの」（未 checkout のサブモジュール、失敗した collector、履歴）。ここに何かあればまず確認する。
2. **ホットスポット（ファイル）／（関数）** — 上位 `--top` 件（既定 20）。関数は `path:line` と根拠のルール。
3. **大きいファイル／大きいクラス** — `size` の指摘を大きい順に、それぞれ `--category-limit` 件まで。「順位」はスコア 0 も含む全ファイルの中でのホットスポットの順位、「関数の最大」は関数 1 つの認知的複雑度の最大値。関数の無いファイルは空欄になる。
4. **カテゴリ別** — complexity・unused・duplication・dependency・bug-risk・simplification・performance・lint、最後に intentional-copy。ファイルのスコア順で、1 カテゴリ `--category-limit` 件（既定 40）まで。

`just analyze` の引数:

| 引数                 | 用途                                                                                        |
| -------------------- | ------------------------------------------------------------------------------------------- |
| `--only NAME`        | その collector だけ流す（繰り返し可）。他の collector の前回の結果は残る                    |
| `--report-only`      | collector を回さず、前回の結果からレポートだけ作り直す（churn は取り直す。数秒）            |
| `--since DATE`       | 変更回数を数える期間（`git log --since`）                                                   |
| `--top N`            | ホットスポットの表の行数（0 で全件）                                                        |
| `--category NAME`    | カテゴリ別の節と `report.json` の `findings` を絞る（ホットスポットと大きさの表は絞らない） |
| `--category-limit N` | カテゴリ別の 1 カテゴリと、大きさの表の件数（0 で全件）                                     |
| `--out DIR`          | 出力先                                                                                      |

失敗した collector があっても他は続き、終了コードが 1 になる。

## ゲートにしていない理由

導入時点で ruff の C901 だけで 241 件、全体で千件を超える指摘がある。lefthook や CI のゲートにするとコミットが止まるだけで、どこから直すかの判断には役立たない。まずレポートで順位を見て直し、ゲート化（件数を増やさない ratchet など）は件数が落ち着いてから別に決める。

[自動リファクタ](./auto-refactor.md)は、同じ collector を変更の前後で流し、狙った指摘が消えて新しい指摘が増えていないかを採否に使う。これは自分の変更だけを比べるもので、リポジトリ全体のコミットは止めない。しきい値（認知的複雑度 15・500 行・ruff の上限）を変えるときは、`workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/gate.toml` も同じ値にする（テストが確かめる）。

## codegraph との棲み分け

- 静的解析レポート — リポジトリ全体で「どこを直すべきか」の一覧。
- [codegraph](../../skills/plugins/topics/skills/codegraph-docs/SKILL.md)（`codegraph_explore`） — 直すと決めた箇所の呼び出し関係・影響範囲。レポートで対象を選んでから使う。
