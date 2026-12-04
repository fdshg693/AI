---
type: Plan Step
status: implementing-done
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

2026-12-04 にユーザーと決定: **(c) 端末側で `python` を用意する。スキルは書き換えない。** ただし `python` は apt の `python-is-python3` ではなく、uv で入れる。

- 素の macOS にも `python` は無い（[registrars.py](../../tools/skill-tools/skill_tools/hooks/registrars.py) の `_python_command` の注記）。各端末は自分で `python` を用意して動かしている。Windows は uv の CPython 3.13.9、Mac は Homebrew の `python3` に `alias python=python3`（`~/C/SETTINGS` の `hosts/*`）。WSL のルールも「Python 管理には必ず uv」
- WSL では `uv python install 3.13 --default` で `~/.local/bin/` に `python`・`python3`・`python3.13`（uv の CPython 3.13.9、Windows と同じ版）を置いた。sudo 不要。`~/.local/bin` は PATH で `/usr/bin` より前にあるので、`python3` も uv の 3.13 になる。`--default` は uv 0.11.7 では experimental 扱いで警告が出る
- 確認: `meta`・`skill-group` スキルの注入スクリプトが `python` で動いた
- 配布先（公開サイトの ZIP など）で `python` が無い素の Linux・macOS では、スキルは動かないまま。今回は直さないことにした
- 文書: README の「取得」節の WSL の注意に 1 行足した。スキルの書き方の規約は変えない（今までどおり `python` を前提にする）

完了記録は [progress/07-completion.md](progress/07-completion.md)。

## 進め方

- **実行主体**: 書き方の候補比較はメインが行い、(a)〜(d) の選択はユーザーに AskUserQuestion で確認する（Windows・macOS の利用者にも影響するため）。決まった後の機械的な書き換えは、プラグインごとにサブエージェントへ委任してよい（採否・例外の判断はメイン）。
- **TODO化**: 調査と方式決定で 1 TODO。書き換えはプラグイン（`skills/plugins` の各プラグイン、`maintenance/plugin`）ごとに 1 TODO、規約追記で 1 TODO。
