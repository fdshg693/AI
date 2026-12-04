---
type: Plan Step
status: planning-research
---

# Step 7: スキルが素の `python` を呼んでいて WSL で動かない問題を直す

> [00-overview.md](00-overview.md) の続き。プランレビューで見つかった抜けを追加したステップ。Step1 の後ならいつでも着手できる（02 を待たない）。影響が大きいので 03〜05 より先に行う。

## やること

Ubuntu（WSL）には `python` コマンドが無く `python3` だけがある。スキルが Python を素の `python` で呼んでいる箇所は WSL・素の Linux で失敗する。

- SKILL.md の動的コンテキスト注入 `` !`python …` ``: 24 ファイル。失敗するとスキル起動時の注入が欠ける。主なもの: `maintenance/plugin/skills/exploring-this-repo`・`meta`・`skill-maintenance`（AGENTS.md が参照を指示しているスキル）、`skills/plugins/topics/skills/codegraph-docs`、`skills/plugins/cc-knowledge/skills/claude-code-docs` などの `*-docs` 系、`okf-spec`
- 本文の手順で `python <script>.py` を案内している md: 約 65 ファイル（`output/` を除く）。例: `maintenance/plugin/skills/committing`（`python …/commit.py`。このプラン自体のコミットでも使う）、`skills/plugins/cicd/.../diagnosing-actions`

書き方を 1 つに決め、全スキルを揃え、規約に書く。

## 調査観点

- 書き方の候補と各 OS での可否
  - (a) `python3` に書き換える — Windows では `python3` が Microsoft Store のスタブで失敗することがある（`registrars.py` のコメント）
  - (b) `uv run python`／`uv run --script` — uv が前提になる。配布先（公開サイトの ZIP 経由で入れる利用者）に uv があるとは限らない
  - (c) 端末側で `python` を用意する（Ubuntu の `python-is-python3`、README に手順を書く）— スキルは変えない。WSL・Linux の利用者に手順が増える
  - (d) 動的注入だけ `python3 … || python …` のように両方試す — Claude Code の `` !`…` `` がどのシェルで実行されるか（Windows では Git Bash か PowerShell か）を確認する必要がある
- 対象の正確な一覧: `rg -l '!`python ' -g SKILL.md`、`rg -l '(^|[ `])python [^ ]+\.py' -g '*.md'`（`output/` などの取り込みドキュメントは除く）。プラグイン 4 か所（`skills/plugins`・`maintenance/plugin`・`tools/_plugin`・`agent-compat/_plugin`）
- 既存の規約: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md`、スキルの書き方を定めた文書（`skills/plugins/cc-knowledge/skills/writing-skill`）に Python の呼び方の記述があるか

## 調査結果

（実行時に記入。採った書き方と理由。決まったら次を足して実装ステップとして進める）

実装に移るときに書くこと:

- **触るファイル**: 対象 SKILL.md・md の一覧（サブモジュール `skills` と、アンブレラの `maintenance/plugin` で 2 段階コミット）。規約文書
- **決定事項**: 書き換える場合はスキルごとに `meta.version` を上げる（`just --justfile maintenance/scripts/justfile skill-version-bump`）。`committing` スキルを書き換える間は、そのスキルの手順でコミットできることを最初に確かめる
- **ルール更新ポイント**: 「スキル・SKILL.md の `` !`…` `` で Python を呼ぶときの書き方」を `changing-skills-and-tools` かスキル執筆の規約文書に追記

## 進め方

- **実行主体**: 書き方の候補比較はメインが行い、(a)〜(d) の選択はユーザーに AskUserQuestion で確認する（Windows・macOS の利用者にも影響するため）。決まった後の機械的な書き換えは、プラグインごとにサブエージェントへ委任してよい（採否・例外の判断はメイン）。
- **TODO化**: 調査と方式決定で 1 TODO。書き換えはプラグイン（`skills/plugins` の各プラグイン、`maintenance/plugin`）ごとに 1 TODO、規約追記で 1 TODO。
