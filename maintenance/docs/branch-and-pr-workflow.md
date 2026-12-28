---
type: Repo Convention
title: ブランチ運用とmainへのPR手順（サブモジュール込み）
description: "Explains how this umbrella and its submodules are branched and merged: `main` is the default branch everywhere, each machine keeps one fixed working branch name (e.g. `windows`), recorded in the umbrella's per-worktree git config `umbrella.workBranch` and used with the same name in the umbrella and every submodule, changes reach `main` only through pull requests (submodule PRs first, then a pointer update, then the umbrella PR), PRs are merged with a merge commit so the working branch can fast-forward afterwards, `main` is brought back into the working branch after every merge, and a messy working branch is deleted and recut from `main`. Use when opening a PR to main, merging one, deciding or recording the working branch name (`umbrella.workBranch`) on a new machine or worktree, bringing an updated main back into the working branch, or when a working branch has diverged and needs to be recut."
tags: [repo-wide]
status: draft
---

# ブランチ運用とmainへのPR手順（サブモジュール込み）

アンブレラとサブモジュール（[repo-layout](./repo-layout.md#サブモジュール)）は別々のリポジトリなので、ブランチも PR もリポジトリごとにある。本ドキュメントは、それらを 1 つの作業セットとして扱うためのブランチ名・PR の順番・取り込みの規約を定める。`just branch-*` レシピ自体の動作は [repo-layout の「作業ブランチ」](./repo-layout.md#作業ブランチアンブレラとサブモジュールで揃える)を参照。

## ブランチの規約

- **`main` がメインブランチ。** アンブレラも全サブモジュールも既定ブランチは `main`。`main` への直接コミットは `pre-commit` がブロックする。
- **作業ブランチは端末ごとに 1 つの固定名。** `windows` のように端末（環境）ごとに名前を決め、作業のたびに新しいブランチを切らず、その名前を使い続ける。他の端末・エージェントと名前が重ならないようにする（例: `windows`・`windows2`・`claude-cloud`）。
- **作業ブランチ名は git config に置く。** アンブレラの worktree 単位の config `umbrella.workBranch` に記録する（コミットされない）。手順のコマンドはこの値を使い、ブランチ名を直書きしない。設定方法は次節。
- **アンブレラと全サブモジュールで同じ名前にする。** アンブレラが `windows` ならサブモジュールも `windows`。名前がずれると、どのポインタがどのブランチの commit かが追えなくなる。作るのも切り替えるのも `just branch-new` / `just branch-switch` で全リポジトリまとめて行う。
- **ブランチ名は、プランの着手のロックの着手者名にもなる。** 別の端末や worktree と同じ名前だと、相手のロックを自分のものと取り違える。手順は [plan-lock](../../plans/guides/plan-lock.md)。
- **並行して別の作業をしたいときは、ブランチを増やさず作業場所を増やす。** 別の端末を使うか、git worktree で別の作業ツリーを作り、そこに別の固定名（`windows2` など）を割り当てる。1 つの作業ツリーで複数のブランチを行き来しない。
- **`main` へは PR 経由でだけ入れる。** ローカルで `main` にマージして push しない。

## 作業ブランチ名を設定する

新しい端末で clone したとき、または git worktree を作ったときに 1 回だけ行う。

```sh
just branch-work windows     # umbrella.workBranch を設定（この worktree だけ）
just branch-switch --create  # 全リポジトリを作業ブランチへ（無ければ origin/windows を追跡、それも無ければ今の HEAD から作る）
just branch-status           # 先頭に "work branch: windows"。外れているリポジトリには "(not windows)" が付く
```

- 値は `git config --worktree` で `.git/config.worktree`（追加の worktree では `.git/worktrees/<name>/config.worktree`）に入る。`just branch-work` が `extensions.worktreeConfig` を有効にする。
- 新しめの git は `git worktree add` で元の worktree の `config.worktree` をコピーするので、追加した worktree では名前が元と同じになる。そのまま使わず `just branch-work windows2` のように付け直す。
- 今の値は `just branch-work`（未設定なら終了コード 1）。以下の手順では `WB=$(git config umbrella.workBranch)` で取り出して使う。

## mainへのPR手順

変更がサブモジュールとアンブレラにまたがるときも、2 段階コミット（[repo-layout の「コミットは 2 段階」](./repo-layout.md#コミットは-2-段階)）と同じく**サブモジュールが先、アンブレラが後**。アンブレラの `main` が、サブモジュールの `main` に無い commit を指さないようにするため。

1. **状態を確かめて push する。**

   ```sh
   just branch-status   # 全リポジトリが作業ブランチにいて、未コミットが無いこと
   just branch-push     # サブモジュール → アンブレラの順に push
   ```

   `just branch-status` は `origin/<作業ブランチ>` との差しか出さない。`main` との差（PR を出す対象）は別に見る。

   ```sh
   git fetch origin && git submodule foreach --quiet 'git fetch --quiet origin && echo "$name: $(git rev-list --count origin/main..HEAD) ahead"'
   ```

2. **変更のあるサブモジュールで PR を出してマージする。** `main` との差があるサブモジュールだけが対象（上の `ahead` が 0 でないもの）。コミットが複数あるときは `--fill` のタイトル（直近の件名かブランチ名）が全体を表さないので、`--title` で付け直す。

   uv workspace のメンバーを変えたときは、**マージする前に、そのテストを手元で流す**。サブモジュールの CI はメンバーのテストを動かさない（理由は [ci-policy](./ci-policy.md#どこで動かすか)）。アンブレラのルートで、変えたメンバーのパスを渡す。

   ```sh
   just --justfile maintenance/scripts/justfile workspace-test tools/skill-tools
   ```

   通ったら、PR を出してマージする。

   ```sh
   WB=$(git config umbrella.workBranch)   # アンブレラで取り出しておく
   cd <submodule>
   gh pr create --base main --head "$WB" --fill
   gh pr merge --merge     # マージ方式は下の「マージ方式」
   ```

3. **サブモジュールの作業ブランチに `main` を取り込み、アンブレラのポインタを合わせる。**

   ```sh
   cd <submodule>
   git fetch origin && git merge --ff-only origin/main && git push
   cd ..
   git add <submodule>  # ポインタがサブモジュールの main の commit を指す
   ```

   アンブレラで `chore(repo): update <submodule> pointer` としてコミットし（`committing` スキルのラッパーを使う）、`just branch-push`。

   merge commit でマージしていれば、作業ブランチの commit は手順 2 の時点で `main` から辿れるので、ポインタを動かさなくてもアンブレラの `main` が壊れることはない。それでもここで合わせるのは、後で「mainの更新を取り込む」と各サブモジュールの HEAD がマージ commit に進み、ポインタとずれる（`just sub-status` が警告する）ため。その更新を別の PR に回さず、このアンブレラ PR に含める。

4. **アンブレラで PR を出してマージする。** 本文に、先にマージしたサブモジュールの PR を列挙する。手順 2 と並行して先に draft で出しておき、ポインタ更新を push してから `gh pr ready` にしてもよい。CI の `umbrella-check.yml` が生成物の再生成漏れ・`uv lock --check`・全メンバーのテストを検査する。必須チェックなので、落ちている間や終わる前はマージできない（[ci-policy の「必須チェック」](./ci-policy.md#必須チェック)）。管理者は `--admin` で回避できてしまうので、`gh pr checks` で通ったことを見てからマージし、`--admin` は付けない。

   ```sh
   gh pr create --base main --head "$WB" --fill
   gh pr checks --watch    # 全チェックが終わるまで待つ。落ちたら終了コードが 0 以外
   gh pr merge --merge
   ```

5. **アンブレラの作業ブランチに `main` を取り込む**（次節）。

サブモジュールだけの変更でも、手順 3〜4 のポインタ更新 PR をアンブレラに出す。サイトの公開などはアンブレラのポインタ更新で動くため（[repo-layout の「CI とリリース」](./repo-layout.md#ci-とリリース)）。

### マージ方式

PR は **merge commit**（`gh pr merge --merge`）でマージする。squash・rebase にすると、作業ブランチの commit が `main` の祖先にならず、次のようになる。

- 作業ブランチに `main` を fast-forward で取り込めず、同じ変更が 2 系統の履歴に分かれる。
- アンブレラが指していたサブモジュールの commit が `main` から辿れなくなる。

GitHub のリポジトリ設定では squash・rebase も許可されたまま（全リポジトリ）なので、Web UI のマージボタンの既定に注意する。squash・rebase でマージしてしまったら、下の「ブランチを切り直す」で作業ブランチを `main` から作り直す。

## mainの更新を取り込む

自分の PR がマージされたとき、または他の端末・エージェントの PR で `main` が進んだときは、作業ブランチに `main` を取り込む。

```sh
# サブモジュールごと（変更が無いものも含めて）
git -C <submodule> fetch origin && git -C <submodule> merge origin/main
# アンブレラ
git fetch origin && git merge origin/main
just sub-status      # ポインタと各サブモジュールの HEAD がずれていないか
just branch-push
```

- 取り込みもサブモジュールが先。アンブレラの `main` のポインタが指す commit を、サブモジュール側に先に持ってくるため。
- 自分の未マージの commit が無ければ fast-forward になる。ある場合は merge commit ができる。
- アンブレラの merge でポインタが衝突したら、そのサブモジュールの作業ブランチの HEAD（`main` を取り込んだ後のもの）を `git add <submodule>` で採る。
- `just sub-sync` は使わない（全サブモジュールを `main` に戻してしまう）。

## ブランチを切り直す

取り込みの merge commit が重なった、squash でマージされた、試行錯誤の commit が残ったなどで作業ブランチが汚くなったら、直さずに消して `main` から切り直す。

```sh
WB=$(git config umbrella.workBranch)
just branch-status                        # 未 push・未マージの commit が無いことを確かめる
just branch-switch main
just branch-delete "$WB" --remote --force # 未マージ扱いでも消す（中身が main に入っていることを確かめてから）
git fetch origin && just sub-init         # main とポインタの指す commit を最新にする
just branch-new --from origin/main        # 名前を省くと umbrella.workBranch
just branch-push
```

- `just branch-switch main` は、ローカルの `main` が `origin/main` より遅れていれば fast-forward する。古い `main` のままだと、次の `just` が古いスクリプトと古い `.gitmodules`（後から足したサブモジュールが対象外になる）で動く。`branch-*`・`links-*` レシピと Git hooks（`pre-commit`・`post-checkout`）は `uv run --frozen` で動くので、その副作用で `uv.lock` が書き換わることはない（更新はアンブレラのポインタ更新のコミットの `uv lock` ジョブが行う）。それより古い `main` で `uv.lock` が書き換わって fast-forward が止まったら、`git checkout -- uv.lock` ではなく `git show HEAD:uv.lock > uv.lock` で戻す（`git checkout` は `post-checkout` フックを起こして、また書き換える）。`main` に自分の commit があって fast-forward できなかったと表示されたら、先に解消する。
- `branch-new --from origin/main` は `origin/main` を追跡先にしないので、直後の `just branch-push` で `origin/<作業ブランチ>` ができる。
- `--force` は、作業ブランチの変更がすべて `main` に入っている（squash 済みを含む）ときだけ使う。`git log "origin/main..$WB"` に残っている commit の中身を確かめてから消す。
- 他の端末が同じ名前のブランチを使っていないこと（端末ごとに固定名にしている理由）。

## 関連

- [repo-layout](./repo-layout.md) — サブモジュールの構成、2 段階コミット、`just branch-*` レシピ
- [lefthook-automation](./lefthook-automation.md) — `main` への直接コミットをブロックする `pre-commit`
- [gh-actions-lifecycle](./gh-actions-lifecycle.md) — PR で走る CI
- [ci-policy](./ci-policy.md) — テストをいつ・どこで動かすかの方針
