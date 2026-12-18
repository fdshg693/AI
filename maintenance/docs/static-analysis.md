---
type: Design Decision
title: 静的解析によるリファクタ候補のホットスポット
description: Explains how `just analyze` finds refactoring candidates across the umbrella and every submodule — which tools it runs and why (ruff analysis profile, lizard, vulture, jscpd, grimp import cycles, knip), how targets come from `git ls-files` with path exclusions, how findings are ranked as hotspots (git change count x cognitive complexity), how to read temp/static-analysis/report.md and report.json, how to add exclusions or vulture whitelist entries, and why it is a report rather than a lefthook/CI gate. Use when looking for what to refactor next, reading or re-generating the static-analysis report, adding or tuning a collector, or when a finding looks like a false positive.
tags: [maintenance, repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-12-17T00:00:00Z }
status: draft
---

# 静的解析によるリファクタ候補のホットスポット

アンブレラと全サブモジュールの Python・TS/JS に静的解析をかけ、「よく変更される × 複雑」なファイル・関数から順に並べたレポートを作る。どこから直すかを決めるための一覧で、コミットや CI を止めるゲートではない。

```text
just analyze                      # collector 6 本＋レポート（約 30 秒）
just analyze --report-only --top 50   # collector を回さず、レポートだけ作り直す
```

実装は [maintenance/scripts/analysis/](../scripts/analysis/)（責務は [maintenance/scripts/AGENTS.md](../scripts/AGENTS.md)）。リファクタに着手するまでの流れは [finding-refactor-targets](../plugin/skills/finding-refactor-targets/SKILL.md) スキル。

## 何を使って何を見るか

| collector | ツール                        | 見るもの                                                                                   | カテゴリ                                                        |
| --------- | ----------------------------- | ------------------------------------------------------------------------------------------ | --------------------------------------------------------------- |
| `ruff`    | ruff（解析用プロファイル）    | 分岐・文・引数の多すぎ（C901・PLR09xx）、bugbear・simplify・perflint                       | complexity・bug-risk・simplification・performance・unused・lint |
| `lizard`  | lizard                        | Python・TS/JS の関数ごとの認知的複雑度・CCN・NLOC。認知的複雑度 15 超を指摘にする          | complexity                                                      |
| `vulture` | vulture（Python API で 1 回） | 未使用の関数・変数・import（確信度 60 以上）                                               | unused                                                          |
| `jscpd`   | jscpd                         | 100 トークン以上のコピペ。配布の単位が違うファイル同士の重複は `intentional-copy` に分ける | duplication・intentional-copy                                   |
| `imports` | grimp                         | uv workspace メンバーのパッケージ内の import 循環                                          | dependency                                                      |
| `knip`    | knip                          | TS/JS パッケージの未使用ファイル・export・依存                                             | unused                                                          |

- 型検査（ty・mypy・pyright）は入れていない。注釈がそろっていないので、件数の多さが型注釈の不足しか示さないため。
- ruff の解析用プロファイルは [ruff-analysis.toml](../scripts/analysis/ruff-analysis.toml)。ルートの `pyproject.toml` を `extend` して `--config` で渡すので、普段の `ruff check`・`just py-lint`・pre-commit の結果は変わらない。
- Python のツールはルートの `pyproject.toml` の `analysis` dependency group、Node のツール（jscpd・knip）はルートの `package.json` の devDependencies で版を固定している。`just analyze` は `uv run --frozen --group analysis` で動くので、`uv sync` 直後の初回は group の導入で遅くなる。
- 外部ツールにはファイル一覧を argv で渡さない（Windows のコマンドライン上限を超える）。一覧ファイル・設定ファイル・Python API で渡す。

## 対象と除外

- 対象は全リポジトリの `git ls-files --recurse-submodules` から拡張子で選ぶ。ファイルシステムを走査しないので、Junction・`node_modules`・gitignore 済みの生成コピー（`.cline/skills/` など）は最初から入らない。
- **index に無いファイルは解析されない。** 新しく作ったファイルを見たいときは `git add` してから流す。checkout されていないサブモジュールは「解析しなかったもの」に出る。
- 追跡されている生成物・意図的な複製は [targets.py](../scripts/analysis/targets.py) の `EXCLUDE_PATTERNS` で外す（agent-tooling の `hooks/generated/`、`.claude/workflows/`、`plans/*/rough/`、`templates/starter/`）。足すのは「手で直さないファイル」だけにする。複雑だから・指摘が多いから外す、はしない。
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

## スコアとレポート

出力は gitignore 済みの `temp/static-analysis/`。`report.md` が人とエージェント向け、`report.json` に全指摘がある。

- **ファイルのスコア** = (変更回数 ÷ 最大の変更回数) × (認知的複雑度の合計 ÷ 最大の合計)。0〜1。合計は lizard が返したそのファイルの関数の値。
- **関数のスコア** = 認知的複雑度 × そのファイルの変更回数。
- 変更回数は全リポジトリの `git log` から数える。rename は今のパスに寄せ、一括コミット（`refactor(repo)` など。判定は [rank_skill_risk.py](../scripts/skill/query/rank_skill_risk.py) の `is_bulk_commit`）は数えない。コード以外のファイル（`.md`・`.yaml`）も数えるが、スコアは lizard が関数を返すファイルにしか付かないので順位には影響しない。
- 各 collector の指摘は**スコアに足さない**。ホットスポットの「根拠」列として並べる。ツールごとに件数の出方が違い、足すと指摘の多いツールが順位を決めてしまうため。
- 浅い clone などで履歴が取れないリポジトリがあると、全体を認知的複雑度だけの順位にし、そのことを「解析しなかったもの」に書く。
- 履歴は 2026-11-10 から始まっていて、既定は全期間。履歴が半年を超えたら既定の期間を直近 6 か月にする予定。それまでは `--since` で絞る。

`report.md` の構成:

1. **概要** — 対象の件数、履歴、collector ごとの件数とカテゴリ、「解析しなかったもの」（未 checkout のサブモジュール、失敗した collector、履歴）。ここに何かあればまず確認する。
2. **ホットスポット（ファイル）／（関数）** — 上位 `--top` 件（既定 20）。関数は `path:line` と根拠のルール。
3. **カテゴリ別** — complexity・unused・duplication・dependency・bug-risk・simplification・performance・lint、最後に intentional-copy。ファイルのスコア順で、1 カテゴリ `--category-limit` 件（既定 40）まで。

`just analyze` の引数:

| 引数                 | 用途                                                                             |
| -------------------- | -------------------------------------------------------------------------------- |
| `--only NAME`        | その collector だけ流す（繰り返し可）。他の collector の前回の結果は残る         |
| `--report-only`      | collector を回さず、前回の結果からレポートだけ作り直す（churn は取り直す。数秒） |
| `--since DATE`       | 変更回数を数える期間（`git log --since`）                                        |
| `--top N`            | ホットスポットの表の行数（0 で全件）                                             |
| `--category NAME`    | カテゴリ別の節と `report.json` の `findings` を絞る（ホットスポットは絞らない）  |
| `--category-limit N` | カテゴリ別の 1 カテゴリの件数（0 で全件）                                        |
| `--out DIR`          | 出力先                                                                           |

失敗した collector があっても他は続き、終了コードが 1 になる。

## ゲートにしていない理由

導入時点で ruff の C901 だけで 241 件、全体で千件を超える指摘がある。lefthook や CI のゲートにするとコミットが止まるだけで、どこから直すかの判断には役立たない。まずレポートで順位を見て直し、ゲート化（件数を増やさない ratchet など）は件数が落ち着いてから別に決める。

## codegraph との棲み分け

- 静的解析レポート — リポジトリ全体で「どこを直すべきか」の一覧。
- [codegraph](../../skills/plugins/topics/skills/codegraph-docs/SKILL.md)（`codegraph_explore`） — 直すと決めた箇所の呼び出し関係・影響範囲。レポートで対象を選んでから使う。
