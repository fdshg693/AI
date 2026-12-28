---
# 前提: アンブレラのルートで動かす（`just analyze` はアンブレラにしか無い）。
# 同梱スクリプトは置かない。決定論は maintenance/scripts/analysis/。
# ツール・スコア・除外の説明の正本は maintenance/docs/static-analysis.md。このスキルは流し方と読み方だけ。
# ai-tools.yaml には登録しない。
name: finding-refactor-targets
description: Runs this repository's static analysis (`just analyze`) and reads temp/static-analysis/report.md to pick what to refactor next — hotspots ranked by git change count x cognitive complexity, with ruff/lizard/vulture/jscpd/grimp/knip findings as evidence — then narrows one target before editing. Also reads oversized files and classes from the report's size tables and decides whether to split them, fix only a function, or leave them as they are. Use when asked what to refactor, where the code is most tangled, whether any file or class is too large or should be split, to clean up dead or duplicated code, or to act on the static-analysis report.
meta:
  tag: []
  requires_repo_tools: maintenance/scripts/justfile
  requires_env: none
  dependencies: uv, pnpm, just
  requires_install: none
  requires_hooks: none
  requires_skills: codegraph-docs, committing, running-auto-refactor
  status: experimental
  description: just analyze のレポートからリファクタ対象を 1 件選んで着手するまでと、大きいファイル・クラスを分けるか判定する手順
  version: 0.1.6
---

# リファクタ対象を探す

`just analyze` のレポートから直す対象を選び、1 件ずつ着手する。ツール・スコアの意味・除外と whitelist の決め方の正本は [static-analysis](../../../docs/static-analysis.md)。ここには流し方と読む順だけを書く。

## 1. レポートを作る

アンブレラのルートで:

```text
just analyze
```

約 30 秒。出力は `temp/static-analysis/`（gitignore 済み）。

- すでに `report.md` があり、コードを変えていなければ流し直さない。期間や件数だけ変えたいときは `just analyze --report-only --since 2026-12-01 --top 50`（数秒）。
- 1 つのツールだけ流し直すなら `--only <name>`（`ruff`・`lizard`・`vulture`・`jscpd`・`imports`・`knip`・`size`）。
- index に無い新しいファイルは解析されない。見たいなら先に `git add`。
- 終了コード 1 は collector の失敗。レポートは出るので、概要の「解析しなかったもの」で何が欠けたかを確かめる。

## 2. 読む順

`temp/static-analysis/report.md` を読む。全部を読み込まない。入口は 2 つあり、「次に何を直すか」ならホットスポット、「大きすぎるものは無いか」なら大きさの表から読む。どちらでも 1 は先に確かめる。

1. **概要の「解析しなかったもの」** — 未 checkout のサブモジュール・失敗した collector・履歴の欠け。あれば順位の前提が崩れているので、ユーザーに伝える。
2. **ホットスポット（ファイル）** — 上位から候補にする。「変更」が多く「認知的複雑度」も高いものが、直す価値が高い。
3. **ホットスポット（関数）** — 選んだファイルの中で、どの関数から手を付けるか。根拠のルール（`ruff:C901` など）が何を指しているかを見る。
4. **大きいファイル／大きいクラス** — 変更が少なくホットスポットに出ないものも載る。大きいだけでは直す理由にならないので、手順 4 で読んで判定する。
5. **カテゴリ別** — 目的がはっきりしているとき（未使用を消したい → `unused`、重複 → `duplication`、循環 → `dependency`）は `--category` で絞って読む。`intentional-copy` は直さない。

特定のパスの指摘を全部見たいときは、Markdown ではなく `report.json` の `findings` を `path` で絞る。

## 3. 1 件に絞って着手する

1. 候補を 1〜3 件に絞り、理由（変更回数・複雑度・根拠）を添えてユーザーと決める。順位だけで決めない — いま触る予定の領域、テストの有無、サブモジュールの持ち主も判断材料にする。
2. 対象のファイル・関数の呼び出し関係と影響範囲を [codegraph-docs](../../../../skills/plugins/topics/skills/codegraph-docs/SKILL.md)（`codegraph_explore`）で取ってから直す。
3. vulture・knip の「未使用」は消す前に、動的呼び出し・エントリポイント・テストからの使用を確かめる。誤検知なら [static-analysis](../../../docs/static-analysis.md) の「誤検知の扱い」に従って whitelist に足す。
4. 直したらそのリポジトリのテストを流し、`just analyze --only ruff --only lizard` などで指摘が減ったことを確かめる。
5. コミットは [committing](../committing/SKILL.md)。サブモジュールの中を直したら 2 段階。

大きな対象（複数ファイルにまたがる分割など）は、着手前に、そのコードがあるリポジトリの `plans/` にプランを書く。

### 手で直すか、自動リファクタに渡すか

1 で決めた対象が次をすべて満たすなら、2〜5 の代わりに [running-auto-refactor](../running-auto-refactor/SKILL.md) に渡せる。課金を伴うので、費用の上限もユーザーと決める。

- Python のコードで、振る舞いを変えない
- 1 つのリポジトリの、1 つの関数かパッケージに収まる
- `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/scope.toml` の対象外に入っていない

数分で直せるもの、未使用の削除、ファイルやクラスの分割は、手で直す。使いどころと実測は [auto-refactor](../../../docs/auto-refactor.md)。

## 4. 大きいファイル・クラスを読んで判定する

大きさの表から 1〜3 件を選ぶ。[static-analysis](../../../docs/static-analysis.md) の「大きくてもそのままにするもの」に載っているものは、行数が記録の 1.25 倍以上に増えたときだけ選び直す。コードを読み、次の観点で確かめる。

1. **責務** — 役割を 1 文で言えるか。「A と B をする」になるなら、その境目が分け目の候補。取得 → 整形 → 出力のように 1 つの目的の段階が並ぶだけなら、責務は 1 つと数える。
2. **変更理由** — 別々の理由で別々の部分が変わっているか。`git log` で確かめる。履歴が少なければ「分からない」とし、当たったことにしない。
3. **状態の共有** — クラスのメソッドが、互いに重ならない属性の組を使っていないか。
4. **依存** — 分けた後に循環 import や引数の受け渡しが増えないか。呼び出し関係は `codegraph_explore` で取る。
5. **1 ファイルである理由** — 単体で配布する、宣言や対応表が並ぶだけ、置き場所の規約がある、などの事情が無いか。

上から順に当てはめて、1 つに決める。

- **分ける** — 1〜3 のどれかに当たり、4・5 に問題が無い。分け方の案を添えてユーザーと決め、そのコードがあるリポジトリの `plans/` にプランを書く。
- **関数だけ直す** — 分けないが、読んでみて実際に簡単にできる複雑な関数がある。条件や検査が平らに並ぶだけの関数は、複雑度が高くても当てはめない。手順 3 へ進む。直した後もしきい値を超えていれば「そのまま」として記録する。
- **そのまま** — どちらでもない。static-analysis の同じ節に 1 行で記録して終える。

行数だけを理由に分けない。判定をまとめて agentflow に渡さない。

## 5. 機械的な指摘を agentflow でまとめて直す

同じ種類の指摘が多く、直し方を 1 行ずつ書き切れるときは、`agentflow-workflows` の `todo_runner` に書き換えだけをさせる。課金を伴うので、件数と費用の見込みをユーザーに伝えてから始める。起動・記録・取り込み・片付けの手順は [agentflow-dogfood](../../../../workflow/.claude/skills/agentflow-dogfood/SKILL.md)、目標文の型と 1 実行の上限は [task-ideas](../../../../workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md) の「まとめて直すとき」に従う。

1. **選ぶのは自分でやる** — `report.json` の `findings` をカテゴリとリポジトリで絞り、1 件ずつコードを読んで、誤検知と直すと振る舞いが変わるものを外す。件数をそのまま渡さない。
2. **切る** — 1 実行 = 1 リポジトリ・1 カテゴリ。機械的なもの（ruff の bug-risk・simplification・performance）→ 未使用 → 重複 → 循環 → 複雑な関数の順に進め、カテゴリが変わるたびに `just analyze` を流し直す。
3. **決めてから渡す** — 共通関数・分割後の関数の名前とシグネチャ・置き場所・依存の向きは、起動する前に決めて目標文に書く。決められないものは agentflow に渡さず、手順 3 で 1 件ずつ直す。
4. **取り込みも自分でやる** — 差分を読み、指摘の件数を前後で比べ、直した跡に出た別の指摘を手で直してからコミットする。

モデルは sonnet と Codex の terra で直した結果に差が無かった。既定の sonnet でよい（根拠と数値は [model-comparison](../../../../workflow/agentflow-workflows/dogfood/model-comparison.md)）。

## やらないこと

- レポートの件数を減らすためだけに `# noqa` を足す、`EXCLUDE_PATTERNS` に足す
- ランキング上位を順に機械的に書き換える。例外は、ユーザーが頼んだ、対象を指定しない自動リファクタだけ（候補ごとの仕様・ゲート・独立レビューが選択の代わりになる）
- `just analyze` を lefthook・CI に繋ぐ（ゲートにしない方針は [static-analysis](../../../docs/static-analysis.md)）

## このスキルの位置づけ

`maintenance/plugin/` はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。`ai-tools.yaml` へ登録しないこと。
