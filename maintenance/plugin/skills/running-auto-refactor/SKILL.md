---
# 前提: アンブレラのルートで動かす。サブモジュールは全部 checkout 済みであること。
# 認証は ANTHROPIC_API_KEY か、claude CLI のログイン。run・resume・trial は課金を伴う。
# 使いどころ・設計判断・品質の正本は maintenance/docs/auto-refactor.md、コマンドの詳細は workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md。
# このスキルは手順だけを書く。同梱スクリプトは置かない。
# ai-tools.yaml には登録しない。
name: running-auto-refactor
description: Runs this repository's automated refactoring (`just auto-refactor`) on a chosen package, function or described problem from start to finish — agreeing on the target and budget, launching and watching the run, resuming a stopped one, auditing every adopted change with an independent agent, merging the approved ones into the submodules, carrying skipped candidates over, and removing the clone. Use when asked to refactor something automatically, to continue, check on or stop an auto-refactor campaign, to audit or merge its results, or to clean up leftover clones under ~/.local/share/auto-refactor.
meta:
  tag: []
  requires_repo_tools: workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor, justfile
  requires_env: none
  dependencies: uv, pnpm, just, git
  requires_install: none
  requires_hooks: none
  requires_skills: finding-refactor-targets, committing
  status: experimental
  description: 場所を指定した自動リファクタの起動・監査・取り込み・片付けの手順
  version: 0.1.9
---

# 自動リファクタを回す

対象を決める → 回す → 監査する → 集めて確かめる（`combine`）→ 取り込む → 判断を引き継ぐ → 片付ける、の順に進める。コマンドはすべてアンブレラのルートで打つ。`<id>` は自分で付けるキャンペーンの名前（英数字と `. _ -`）。

Mac では、始める前にスリープを防ぐ（`caffeinate -i -t 10800` をバックグラウンドで起動し、終わったら止める）。`run` が防ぐのは自分の実行中だけで、そのあとの監査やクローンの作成の間に Mac が眠ると、そこで止まる。長い処理を待つ間は、ときどき進み具合を確かめてユーザーに伝える。

ユーザーの了承が要るのは 3 か所: **課金の前**（対象と費用の上限）、**取り込みの前**（監査の結果。`combine` で採用が外れたら、もう一度）、**クローンを消す前**。push はしない。

## 1. 対象と上限を決める

1. 使ってよい場面かを [auto-refactor の「いつ使うか」](../../../docs/auto-refactor.md#いつ使うか)で確かめる。機能追加・不具合修正・TS/JS には使えない。
2. 対象が決まっていなければ、[finding-refactor-targets](../finding-refactor-targets/SKILL.md) の手順 1〜2 で候補を挙げ、ユーザーと決める。
3. 指定の仕方を選ぶ。言葉で問題を言えるなら説明文、複雑な関数が分かっているなら関数、どちらでもなければパッケージ。説明文は `temp/` の下のファイルに、困っている変更と、直した後に満たしたいことを書く。
4. サイクル数と費用の上限を決める。関数と、問題 1 つの説明文は 1 サイクル。上限は、最初のサイクルに $2.5、1 サイクル増えるごとに $1〜2.5 を足す。残りが次の呼び出しの上限（最大 $1.2）を下回ると、サイクルの途中でも止まる。
5. 対象・サイクル数・費用の上限をユーザーに伝え、了承を得る。

## 2. 回す

クローンに入るのは、アンブレラがコミットで記録している内容だけ。対象に未コミットの変更があれば、先にコミットするかユーザーに聞く。無関係な変更は残っていてよい（`入らないもの` と表示される）。

```sh
(cd workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor && [ -f config.toml ] || cp config.example.toml config.toml)
just auto-refactor run <id> --function tools/foo/foo/a.py::scan --max-cycles 1 --max-cost 2.5
just auto-refactor run <id> --package tools/foo --problem temp/problem.md --max-cycles 1 --max-cost 2.5
just auto-refactor run <id> --package tools/foo --max-cycles 3 --max-cost 7.5
```

- バックグラウンドで起動する。サイクルのほかに、クローンの作成と、開始前の解析・対象と利用者のテストの時間がかかる（合わせて 1〜2 分。利用者の多いパッケージではもっと長い）。全テストは `run` の終わりには流さず、取り込みの前に `combine` で 1 回流す（手順 4）。
- 実行中は、元のチェックアウトのファイルを変えない。サイクル中の変化は「テストが外へ書いた疑い」として記録される。
- 起動時に `警告: 対象に触れる進行中のプランが…` と出たら、挙がったプランを読む。残りの作業が対象と同じ場所を触るなら、止めてユーザーに聞く。パスが書いてあるだけなら続けてよい。ほかの進行中のプランは件数だけが出る（本文に対象のパスが無いもの）。心当たりがあれば `just plans` で確かめる。
- 終了コード 2 は、指定か設定の誤り。課金の前に止まり、クローンも残らない。理由を読んで直し、同じ `<id>` でやり直す。

### 途中経過を見る

標準出力に、サイクルごとの見出しと結果が出る。詳しくは次を読む。開始前のテストと解析が終わるまでは、どちらもまだ無い。

- `temp/auto-refactor/<id>/report.md` — 済んだサイクル・費用・止まった理由
- `temp/auto-refactor/<id>/cycles/NN/` — 今の候補の仕様・差分・ゲートとレビューの結果

### 止める・続ける

- 止めるときは、タスクごと終了させる。バックグラウンドの `run` は Ctrl+C（SIGINT）を無視することがある。採用済みの分は残り、途中の 1 件だけがやり直しになる。
- 続けるときは `just auto-refactor resume <id>`。上限は通算なので、上限で止まったものは `--max-cost` や `--max-cycles` を**合計の値**で上げる。上げる前に、ユーザーの了承を得る。対象は変えられない。
- `report.md` の「終わった理由」が上限・候補切れ以外なら、[README の「結果を読む」](../../../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md#結果を読む)の「止まる条件」で対処を確かめる。

## 3. 監査する

採用が 0 件なら、4 を飛ばして 5 へ進む。

1. `report.md` を読む。節目の検査は「まだ通していない」「取り込む前に combine が要る」と出るのがふつうで、待たずに監査へ進む（`resume` しても流れない）。
2. 採用した**全件**を、作成に関わっていない新しいサブエージェントに監査させる。モデルは [registry/models.yaml](../../../../registry/models.yaml) の complex の役割のうち、起動する AI ツールで使えるもの（Claude Code なら `claude-opus-*`）。渡すもの:
   - `report.md` のパス、クローンのリポジトリのパス（`~/.local/share/auto-refactor/<id>/repo/<リポジトリ>`）、対象のコミット
   - 頼むこと: 差分を読む。変更前後の版を**別の写し**に取り出し、同じ入力を多数与えて振る舞いを比べる。候補が挙げた問題が本当に消えたかを確かめる。足したテストが意味のある確認をしているかを見る
   - 判定は 1 件ずつ「そのまま受け入れる」「手直しが要る」「受け入れない」。根拠と、確かめていないことも書かせる
   - 写しの作り方: `git -C <クローンのリポジトリ> archive <コミット> | tar -x -C <空のフォルダ>` で変更前（`<最初のコミット>^`）と変更後を取り出す。Python はクローンの `.venv/bin/python` を使い、`PYTHONPATH` に写しのソースを先に置く。どちらの版を読んだかを、モジュールの `__file__` で必ず確かめる（確かめないと、クローンの中の版を読んでいることがある）
   - 守らせること: クローンと元のチェックアウトを変えない。期待する結果や合格の基準、ほかの監査の結果は**伝えない**
3. 「手直しが要る」「受け入れない」の全件と、ほかの何件かの差分を自分でも読む。
4. 採用したサイクルに `report.md` の「途中の不合格」（レビュー）があれば、「採用した変更の根拠」にある「前の回」で始まる項目の答えを差分と突き合わせ、本当に直ったかを確かめる。「指摘が誤り」という答えは、根拠まで確かめる。`minor` の指摘は直っていないことがあるので、残っていれば、`combine` のクローンで直すかをユーザーと決める（手順 4）。
5. 破棄は `report.md` の「途中の不合格」を読み、候補に価値が無かったのか、仕組みか実装の失敗かを分ける（手順 5 で使う）。「変更がありません」は直す役が何も変えずに終えたという意味で、理由はその下の答えにある。切り詰められていて足りなければ `cycles/NN/` を見る。
6. 1 件ごとの判定・残った問題・費用をユーザーに見せ、どれを取り込むか了承を得る。

## 4. 集めて確かめ、取り込む

採用した変更はクローンにしか無い。取り込みが済むまで、元の run のクローンも消さない。

### 集めて確かめる（省略しない）

`run` は終わりに全テストを流さない。ここを飛ばすと、ほかのパッケージを壊す変更を見落とす。採用が 1 件でも、run が 1 本でも行う。課金は無い。落ちなければ 6 分ほど、落ちると原因を探すので長くなる。

1. 取り込み先のサブモジュールのコミットが、アンブレラのポインタに入っていることを確かめる。クローンはアンブレラの記録から作るので、遅れていると、取り込む形と違うものを確かめてしまう。
2. 続けて取り込む run をまとめて渡す。監査で了承されなかった採用は `--exclude <run>:<番号>` で除く。`<m>` は新しい名前。バックグラウンドで起動する。

   ```sh
   just auto-refactor combine <m> <id> <id2> --exclude <id>:3
   ```

3. `temp/auto-refactor/<m>/report.md` を読む。
   - 「未確認の採用なし」なら次へ。
   - 採用が外されていたら（終了コード 1）、残りを取り込んでよいか、もう一度ユーザーに聞く。
   - ぶつかって積めない（終了コード 2）なら、run の順番を変えるか、その採用を除くかをユーザーと決め、同じコマンドでやり直す。
   - `environment` で止まったら、`<m>` のクローンの依存を入れ直し（[README の「結果を読む」](../../../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/README.md#結果を読む)）、`--recheck` でやり直す。
4. 監査で決めた手直しは、`<m>` のクローン（`~/.local/share/auto-refactor/<m>/repo/<リポジトリ>`）で直して別のコミットにし、検査をやり直す。取り込んだあとに直すと、確かめていない形になる。

   ```sh
   just auto-refactor combine <m> --recheck
   ```

### 取り込む

取り込むのは、`combine` を通ったブランチ `auto-refactor/<m>` からだけ。`tools` の例。ほかのリポジトリなら `tools` を読み替え、採用が複数のリポジトリにあれば、それぞれで行う:

1. 取り込み先のブランチと状態を確かめる。`main` や detached HEAD なら [committing](../committing/SKILL.md) の手順 0 に従う。対象のファイルに未コミットの変更があれば止まり、ユーザーに聞く。

   ```sh
   git -C tools status -sb
   git -C tools fetch ~/.local/share/auto-refactor/<m>/repo/tools auto-refactor/<m>
   git -C tools merge-base --is-ancestor HEAD FETCH_HEAD && echo "進んでいない"
   git -C tools log --oneline HEAD..FETCH_HEAD   # 了承された件と手直しだけが並ぶか
   git diff --stat $(git -C ~/.local/share/auto-refactor/<m>/repo rev-parse HEAD) HEAD   # アンブレラとほかのサブモジュールの動き
   ```

   「進んでいない」と出なければ、`combine` のあとに取り込み先が進んでいる。新しい名前で `combine` を作り直す。アンブレラの差分に、変えたパッケージが使う・使われるコードの変更があるときも作り直す（プランや文書だけなら要らない）。

2. マージする。衝突は起きない。起きたら確かめた形と違うので、中止して `combine` からやり直す。

   ```sh
   git -C tools merge --no-ff FETCH_HEAD -m "refactor(<パッケージ>): merge auto-refactor <m>"
   git -C tools diff --stat FETCH_HEAD   # 何も出なければ、確かめた形と同じ
   ```

3. 登録済みツール（`registry/repo-tools.yaml`）を変えたなら、版を 1 回だけ上げる。マージではコミット時のフックが版を上げない。版上げと `uv.lock` だけの変更は、確かめ直さなくてよい。

   ```sh
   just --justfile maintenance/scripts/justfile tool-version-bump tools/<変えたパッケージ>/pyproject.toml
   ```

   `skill-tools` を上げたら、`just --justfile maintenance/scripts/justfile skill-tools-help-doc` も流す。

4. [committing](../committing/SKILL.md) の 2 段階で、版上げをサブモジュールで、ポインタをアンブレラでコミットする。`uv.lock` はフックが更新する。ポインタのコミットは、作業ツリーに元からある `uv.lock` の未コミットの変更も一緒に入れてしまう。先に `git status` で確かめ、あればどうするかをユーザーに聞く。版上げが無ければ、サブモジュール側はマージのコミットだけでよく、アンブレラのポインタだけをコミットする。

フックの原本（`agent-compat/hooks/agent-tooling/`）を変えたときは、`just hooks-update && just sub-agent-hooks-update` を流し、ほかの端末でも要ることをユーザーに伝える。

## 5. 見送り・破棄を引き継ぐ

監査と `combine` のあとに行う（`combine` で外れた採用も、元の run の台帳に載る）。渡すのは元の run の ID。引き継いだ候補は、対象のコードが変わるまで選ばれなくなる。

- **引き継ぐ** — 候補に価値が無いか、どう直しても通らないもの。見送りの多くがこれに当たる
- **外す** — 仕組みの不具合・厳しすぎる判定・実装の失敗で破棄したもの。ほかの採用と合わせたときだけ落ちて `combine` で外れたものも含む。直す価値は残っている

同じ候補が何度も外されているなら（`decisions.jsonl` に、同じ題で `excluded` のものがある）、また選ばれて同じ費用がかかる。破棄の理由が毎回同じなら引き継ぎ、違うなら外したうえで、その場所を手で直すかをユーザーに聞く。

```sh
just auto-refactor share-decisions <id> --exclude 3 5   # 外すサイクルの番号。無ければ --exclude ごと省く
```

見送りも破棄も無ければ飛ばす。`workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/decisions.jsonl` が変わったら、`workflow` の中でコミットしてから、アンブレラでポインタを更新する。

## 6. 片付ける

クローンは 1 つ 2GB 以上ある。次を確かめ、ユーザーの了承を得てから消す。

- 取り込むと決めたコミットが、すべて取り込み先にある。`list` の「コミット N 件」は、クローンを作ったあとに増えた数。取り込んでも減らないので、1 件以上なら取り込み先の履歴と突き合わせる。取り込まないと決めた採用があれば、消えることを伝える
- 証跡（`temp/auto-refactor/<id>/`）がある。クローンの外にあるので残る

```sh
just auto-refactor list
just auto-refactor remove <id>          # 元の run
just auto-refactor remove <m>           # combine のクローン
```

クローンのフォルダを `rm -rf` しない。`remove` は、作業用クローンの目印を確かめてから消す。

## やらないこと

- 監査せずに取り込む、`combine` を通さずに取り込む、採用件数を増やすために対象を広げる
- 破棄された候補を通すために、`gate.toml`・`scope.toml`・プロンプトをその場で緩める（変えるときの決まりは [AGENTS.md](../../../../workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/AGENTS.md) の「規則」）
- CI や定期実行に繋ぐ

## このスキルの位置づけ

`maintenance/plugin/` はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。`ai-tools.yaml` へ登録しないこと。
