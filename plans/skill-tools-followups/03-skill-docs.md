---
type: Plan Step
---

# Step 3: 古いスキル名と `gh-pr`

## やること

- `claude-code-memory` の `configuring-settings` を `claude-settings` に、`review` の `pr-check` を `gh-pr` に直す。
- `gh-pr` を、GitHub の remote が無い場所でも読み込めるようにする。
- `gh-pr` に、fork からの PR 作成は対象外だと書く。

## 読むべきファイル

優先度高:

- `skills/plugins/coding/skills/gh-pr/SKILL.md` の「対象リポジトリ」「現在の状態」「PR作成」 — 読み込み時に実行する 3 つのコマンド（`!` で始まる行）と、注意書きを足す場所
- `skills/plugins/coding/skills/gh-pr/README.md` の「対象リポジトリの決まり方」
- `skills/plugins/cc-knowledge/skills/claude-code-memory/SKILL.md` 59 行目、`skills/plugins/coding/skills/review/SKILL.md` 82 行目

- `rg "\|\| echo" skills/plugins --glob SKILL.md` — 読み込み時のコマンドを `|| echo` で終わらせる前例。書き方の決まりは `writing-skill-web/SKILL.md` にある

優先度中:

- `skills/plugins/coding/skills/gh-pr/pr-create.py` — fork で動かない理由（下記）の確認
- `claude-code-docs` スキル — 読み込み時に実行するコマンドの、失敗時の扱いと権限の判定
- [skill-md-commits](../../maintenance/docs/skill-md-commits.md) — `meta.version` の上げ方

## 触るファイル

- 変更: `skills/plugins/cc-knowledge/skills/claude-code-memory/SKILL.md`
- 変更: `skills/plugins/coding/skills/review/SKILL.md`
- 変更: `skills/plugins/coding/skills/gh-pr/SKILL.md`、`README.md`
- 新規: `skills/plugins/coding/skills/gh-pr/pr-list.py`

3 つの `SKILL.md` は `meta.version` も 1 つ上げる。

## 決定事項・注意点／落とし穴

- **読み込み時のコマンドは、失敗しても終了コード 0 で終わらせ、取得できなかったと表示する**。remote が無いと `gh repo view` と `gh pr list` はどちらも `no git remotes found`・終了コード 1 になる（確認済み）。`git branch --show-current` も git リポジトリの外では失敗するので、3 つとも対象にする。書き方は前例の `|| echo "..."` に合わせる。未認証や `gh` が無い場合も同じ経路を通るので、原因を 1 つに決めつけない文にする。
- **権限の落とし穴**: `||` でつないだコマンドは、つないだ先も許可の対象になりうる。`allowed-tools` は `gh`・`git`・`python` しか許していないので、足したコマンドで読み込みが止まらないかを必ず実際に試す。止まるなら、許可の追加より先に、今許可されているコマンドだけで書けないかを考える。
- 取得できなかったときに何をするかも本文に 1 行書く（対象リポジトリのルートへ移るか `-R` を付ける。GitHub に無いリポジトリでは使わない）。
- **fork は「対象外。`gh pr create` を直接使う」と書くだけにする**。`pr-create.py` は fetch・差分の比較・push を `origin` に固定し、既存 PR の検索と既定の base は `gh` が選ぶリポジトリで行う。push 先と PR 先が別になる前提が無いので、`--head` だけ直しても足りない（コードからの判断。実際の fork では試していない）。コードは変えない。
- `review` の `requires_skills` は `none` のままにする。PR を作る場合の案内で、レビュー自体には要らない。

確かめ方:

- remote の無い空の git リポジトリに直した `gh-pr` を置き、Claude Code で読み込めて、取得できなかった旨が出る。
- `.claude/skills/gh-pr/` は導入済みのコピーで、source を直しても変わらない。先に `skill-tools skills update` で更新してから、このリポジトリで、これまでどおりブランチ・リポジトリ・PR 一覧が出る。
- `rg "configuring-settings|pr-check" skills tools maintenance registry templates` が 0 件になる。

## 実行中に判明した変更

- PR 一覧の `"$(git branch --show-current)"` は、通常の権限モードでは事前に検査できず、修正前から読み込みが止まっていた（`|| echo` を足しても同じ。引用符を外しても止まる。Claude Code 2.1.354 で確認）。許可は増やさず、一覧の取得を `pr-list.py` に移した。

## ルール更新ポイント

- `gh-pr/README.md` の「対象リポジトリの決まり方」に、remote が無いときの扱いと、fork が対象外である理由を足す。

## 作業単位

- [x] 古いスキル名 2 件
- [x] `gh-pr` の読み込みと fork の注意書き
- [x] アンブレラで `skills` のポインタを更新

## 進め方

メインのエージェントがそのまま進める。スキルの変更なので、コミット前に [changing-skills-and-tools](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md) で下流を確かめる。
