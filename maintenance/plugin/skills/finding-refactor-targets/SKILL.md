---
# 前提: アンブレラのルートで動かす（`just analyze` はアンブレラにしか無い）。
# 同梱スクリプトは置かない。決定論は maintenance/scripts/analysis/。
# ツール・スコア・除外の説明の正本は maintenance/docs/static-analysis.md。このスキルは流し方と読み方だけ。
# ai-tools.yaml には登録しない。
name: finding-refactor-targets
description: Runs this repository's static analysis (`just analyze`) and reads temp/static-analysis/report.md to pick what to refactor next — hotspots ranked by git change count x cognitive complexity, with ruff/lizard/vulture/jscpd/grimp/knip findings as evidence — then narrows one target before editing. Use when asked what to refactor, where the code is most tangled, to clean up dead or duplicated code, or to act on the static-analysis report.
meta:
  tag: []
  requires_repo_tools: maintenance/scripts/justfile
  requires_env: none
  dependencies: uv, pnpm, just
  requires_install: none
  requires_hooks: none
  requires_skills: codegraph-docs, committing
  status: experimental
  description: just analyze のホットスポットレポートからリファクタ対象を 1 件選んで着手するまでの手順
  version: 0.1.1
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
- 1 つのツールだけ流し直すなら `--only <name>`（`ruff`・`lizard`・`vulture`・`jscpd`・`imports`・`knip`）。
- index に無い新しいファイルは解析されない。見たいなら先に `git add`。
- 終了コード 1 は collector の失敗。レポートは出るので、概要の「解析しなかったもの」で何が欠けたかを確かめる。

## 2. 読む順

`temp/static-analysis/report.md` を上から読む。全部を読み込まない。

1. **概要の「解析しなかったもの」** — 未 checkout のサブモジュール・失敗した collector・履歴の欠け。あれば順位の前提が崩れているので、ユーザーに伝える。
2. **ホットスポット（ファイル）** — 上位から候補にする。「変更」が多く「認知的複雑度」も高いものが、直す価値が高い。
3. **ホットスポット（関数）** — 選んだファイルの中で、どの関数から手を付けるか。根拠のルール（`ruff:C901` など）が何を指しているかを見る。
4. **カテゴリ別** — 目的がはっきりしているとき（未使用を消したい → `unused`、重複 → `duplication`、循環 → `dependency`）は `--category` で絞って読む。`intentional-copy` は直さない。

特定のパスの指摘を全部見たいときは、Markdown ではなく `report.json` の `findings` を `path` で絞る。

## 3. 1 件に絞って着手する

1. 候補を 1〜3 件に絞り、理由（変更回数・複雑度・根拠）を添えてユーザーと決める。順位だけで決めない — いま触る予定の領域、テストの有無、サブモジュールの持ち主も判断材料にする。
2. 対象のファイル・関数の呼び出し関係と影響範囲を [codegraph-docs](../../../../skills/plugins/topics/skills/codegraph-docs/SKILL.md)（`codegraph_explore`）で取ってから直す。
3. vulture・knip の「未使用」は消す前に、動的呼び出し・エントリポイント・テストからの使用を確かめる。誤検知なら [static-analysis](../../../docs/static-analysis.md) の「誤検知の扱い」に従って whitelist に足す。
4. 直したらそのリポジトリのテストを流し、`just analyze --only ruff --only lizard` などで指摘が減ったことを確かめる。
5. コミットは [committing](../committing/SKILL.md)。サブモジュールの中を直したら 2 段階。

大きな対象（複数ファイルにまたがる分割など）は、着手前に `plans/` にプランを書く。

## 4. 機械的な指摘を agentflow でまとめて直す

同じ種類の指摘が多く、直し方を 1 行ずつ書き切れるときは、`agentflow` の `todo_runner` に書き換えだけをさせる。課金を伴うので、件数と費用の見込みをユーザーに伝えてから始める。起動・記録・取り込み・片付けの手順は [agentflow-dogfood](../../../../workflow/.claude/skills/agentflow-dogfood/SKILL.md)、目標文の型と 1 実行の上限は [task-ideas](../../../../workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md) の「まとめて直すとき」に従う。

1. **選ぶのは自分でやる** — `report.json` の `findings` をカテゴリとリポジトリで絞り、1 件ずつコードを読んで、誤検知と直すと振る舞いが変わるものを外す。件数をそのまま渡さない。
2. **切る** — 1 実行 = 1 リポジトリ・1 カテゴリ。機械的なもの（ruff の bug-risk・simplification・performance）→ 未使用 → 重複 → 循環 → 複雑な関数の順に進め、カテゴリが変わるたびに `just analyze` を流し直す。
3. **決めてから渡す** — 共通関数・分割後の関数の名前とシグネチャ・置き場所・依存の向きは、起動する前に決めて目標文に書く。決められないものは agentflow に渡さず、手順 3 で 1 件ずつ直す。
4. **取り込みも自分でやる** — 差分を読み、指摘の件数を前後で比べ、直した跡に出た別の指摘を手で直してからコミットする。

モデルは sonnet と Codex の terra で直した結果に差が無かった。既定の sonnet でよい（根拠と数値は [model-comparison](../../../../workflow/agentflow/dogfood/model-comparison.md)）。

## やらないこと

- レポートの件数を減らすためだけに `# noqa` を足す、`EXCLUDE_PATTERNS` に足す
- ランキング上位を順に機械的に書き換える
- `just analyze` を lefthook・CI に繋ぐ（ゲートにしない方針は [static-analysis](../../../docs/static-analysis.md)）

## このスキルの位置づけ

`maintenance/plugin/` はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。`ai-tools.yaml` へ登録しないこと。
