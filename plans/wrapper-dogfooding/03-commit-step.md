---
type: Plan Step
status: implementing-done
---

# Step 3: 反復ごとの強制コミット（`--commit`）

> [02-runs-cli.md](02-runs-cli.md) の続き。

## やること

`--commit` を付けたとき、各反復のエージェント実行（と Step4 の検証）の後で、workdir に差分があれば強制的にコミットする。コミットにはトレーラ（`Run-Id:` / `Iteration:` など）を付け、実行 ID とコミットを双方向にたどれるようにする。対象は `dogfood/` で始まるブランチだけで、`git commit --no-verify` を使う。

## 読むべきファイル・実行推奨Grep

**差し込む場所を確認するため（優先度: 高）**

- 読む: Step1 後の `wrapper/common/loop.py` — 反復の後処理の順序。コミットは「state の後の写し」「検証（Step4）」の後、「異常終了の判定」の前に入れる（`_iterate` の `# Step3・4 の検証とコミットはここに入る` の位置）。`run_loop` は本体の `_iterate` を `partial` で包み、`(終了コード, stop_reason)` を受けて `recorder.finish` に渡す。`commit_failed` は `common/run_record.py` の `StopReason` に足す
- 読む: `wrapper/common/cli.py` の `add_loop_args` / `check_args` — 共通フラグの足し方
- 読む: `wrapper/common/todo.py` — コミットの件名に使うタスク名を、前後の todo.json の差（新しく `done` になったタスク）から取る

**Git の挙動を確認するため（優先度: 中）**

- 実行: worktree で `git add -A -- . ':(exclude)todo.json' ':(exclude)NEXT.md'` が workdir の外を拾わないこと、`git diff --cached --quiet` の終了コード
- 読む: `../maintenance/lefthook/submodule.yml` — `--no-verify` で飛ばすもの（preflight・整形・check・main 直コミットの禁止）。Step4 の verify で代わりに走らせるものを決める材料

## 触るファイル

### 新規

- `wrapper/common/git_step.py` — `repo_state(workdir)`（Git 管理下か・ブランチ・`HEAD`・state ファイルを除いた未コミットの差分の有無）、`commit_iteration(workdir, message, exclude)`（差分があれば add・commit してハッシュを返す。無ければ None）、トレーラ付きメッセージの組み立て
- `wrapper/common/test_git_step.py` — 一時ディレクトリに `git init` したリポジトリで、差分あり・なし・除外・ブランチ違いの拒否・汚れた状態での開始の拒否を確かめる

### 変更

- `wrapper/common/cli.py` — `add_loop_args` に `--commit`
- `wrapper/common/loop.py` — `run_loop()` に `commit: bool` を足し、反復の後でコミットする。結果を `RunRecorder` に渡す
- `wrapper/common/run_record.py` — 反復ディレクトリに `commit.json`（ハッシュ・件名・`--stat` の要約、差分が無ければ `null`）。`runs.py`（Step2）はキー `hash` / `subject` / `insertions` / `deletions` を読む。ファイル名は `run_record.COMMIT_FILE`。反復とコミットの対応の正はこのファイル（ブランチ・開始時の `HEAD` は Step1 で `meta.json` に入っている）
- `wrapper/runs.py` — `show` の表にコミットの短いハッシュと変更行数
- `wrapper/workflows/todo_runner/todo_runner.py` / `todo_detail_runner/todo_detail_runner.py` — `--commit` を `run()` に通し、起動時の検査（下記）を呼ぶ
- `wrapper/workflows/test_contract.py` — `_LOOPS` に「`--commit` で反復ごとに 1 コミット、トレーラに `Run-Id`」「`dogfood/` 以外のブランチでは起動時に拒否」を足す
- `wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md` — `--commit` の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                              | 理由                                                                                                                                                                                          |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `--commit` は、workdir が Git のワークツリーで、ブランチが `dogfood/` で始まり、state ファイルを除いて差分が無いときだけ起動できる。満たさなければ起動時にエラーで止める                                          | `--no-verify` を許すのは dogfood ブランチだけ（ユーザー確認済み）。開始時に差分があると、1 回目のコミットにエージェントの作業でない変更が混ざる                                               |
| `git commit --no-verify` でコミットする                                                                                                                                                                           | lefthook が落とすと、その反復の差分が記録から抜ける。lint 相当は Step4 の verify で走らせて記録する                                                                                           |
| ステージは `git add -A -- .`（cwd = workdir）に、state ファイル（`todo.json` / `NEXT.md` / `RESULT.json`）の `:(exclude)` を付ける                                                                                | workdir の外は拾わない。state の推移は実行ディレクトリの写し（Step1）で追えるので、コードの履歴に混ぜない。`.git/info/exclude` は全 worktree とメインのチェックアウトで共有されるので触らない |
| メッセージは件名 `dogfood(<workflow>): iter <N> <新しく done になったタスク名 or outcome>`、本文にトレーラ `Run-Id:` / `Iteration:` / `Component:` / `Model:` / `Outcome:` / `Verify:`（Step4。無効なら付けない） | `git log --grep "Run-Id: <id>"` で実行からコミットへ、コミットのトレーラから実行記録へたどれる。件名で `git log --oneline` だけでも流れが読める                                               |
| エージェントが異常終了した回・違反があった回もコミットしてから中断する                                                                                                                                            | 失敗した回の差分こそ見たい。`Outcome:` で区別する                                                                                                                                             |
| キャンセル（Ctrl+C）の回はコミットしない                                                                                                                                                                          | 途中の書きかけを確定させない。worktree に差分が残るので、スキルの片付け手順で扱う                                                                                                             |
| コミットに失敗したら（identity 未設定など）実行を止め、`stop_reason = commit_failed` にする                                                                                                                       | 反復とコミットの対応がずれた記録は使えない                                                                                                                                                    |
| コミットの作成者は Git の設定のまま。`Co-Authored-By` などは付けない                                                                                                                                              | ローカルの dogfood ブランチの記録用。取り込むときに `committing` スキルで正規のコミットを作る                                                                                                 |

- lefthook のフックは worktree でも共有の `hooks/` から呼ばれるが、リポジトリの外の worktree では `extends: ../maintenance/...` が見つからず何もしない。`--no-verify` はそれに頼らないための明示。
- 件名のタスク名は `before/` と `after/` の todo.json の差から取る。`after/` は `after_run` の後の写し（Step1 で順序を組み替え済み）なので、アプリが todo.json を書く `todo_detail_runner` でも反映後の状態で比べられる。取れなければ（異常終了の回など）outcome を件名にする。
- テストの `git commit` は、一時リポジトリで `-c user.name=... -c user.email=... -c commit.gpgsign=false` を付ける（`git_step.py` が付けるのではなく、テストが一時リポジトリの設定に入れる）。user.name の無い CI（アンブレラの `umbrella-check.yml`）と、ユーザーのグローバル設定（署名など）の影響を受けないため。

## 実行中に判明した変更

- 起動時の検査（`check_commit_ready`）はワークフローではなく `run_loop` が `recorder.start()` の前に呼ぶ。2 ワークフローに同じ呼び出しを書かずに済み、拒否した起動では実行ディレクトリを作らない。`commit=True` には `recorder` が必須（無ければ `ValueError`）
- 開始時の検査は workdir 配下の未コミットの変更に加えて、リポジトリ全体のステージ済みの変更も拒否する（`git commit` はインデックス全体を確定するため、workdir の外のステージ済みの変更が混ざる）
- 新しく done になったタスク名は `common/todo.py` の `newly_done_titles()`。`loop.py` が反復ディレクトリの `before/` と `after/` を `load_todo_state` で読んで渡す。トレーラ `Outcome:` は `AgentResult.status`、違反があれば `violation`
- `commit.json` には `files_changed` も入れた。`runs.py` の COMMIT 列は Step2 で実装済みだったので変更なし
- 一時リポジトリのテスト用ヘルパ `make_repo` / `git` は `common/test_git_step.py` に置き、`test_loop.py`・`workflows/test_contract.py` から import する。コミット失敗のテストは `commit.gpgsign=true` と `gpg.program=false`（`--no-verify` で飛ばせない失敗）で作る

## ルール更新ポイント

- `wrapper/common/AGENTS.md`: ファイル一覧に `git_step.py`
- `wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md`: `--commit` の条件（dogfood ブランチ・開始時に差分なし）と、`--no-verify` を使うこと、state ファイルをコミットしないこと
- `wrapper/AGENTS.md`「実行記録」節: トレーラの一覧と `git log --all --grep "Run-Id: <id>"`。「機能 → 置き場所」の表: 反復ごとのコミット → `common/git_step.py`。`cli.py` の行のオプション一覧に `--commit`

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「`git_step.py` とテスト」「`run_loop` / CLI / 2 ワークフローへの配線と契約テスト・`runs.py`・ドキュメント」の 2 項目。
