---
type: Plan Step
status: implementing-done
---

# Step 6: agentflow への FB

> [00-overview.md](00-overview.md) の続き。対象の FB 6 件は概要の表を参照。01〜05 とは独立。

## やること

**CLI（`workflow/agentflow`）**

1. `max_iterations` で止まったとき、残りのタスク数と「同じ目標・同じ作業フォルダで起動し直すと `todo.json` の続きから始まる」ことを表示する。
2. 未完了の `todo.json` がある状態で起動したら、同じ作業フォルダの、完了していない直前の `run_id` を `meta.json` に記録し、`runs show` に「続き: <前の run_id>」と出す。
3. `runs show` の VERIFY 列に、出力の最終行ではなく、失敗したコマンドと終了コードを出す。
4. `--commit` を許すブランチの接頭辞を `config.toml` で変えられるようにする。既定は今と同じ `dogfood/`。
5. `todo_detail_runner` の planner に「model を付けるのは既定から変える理由があるときだけ」と伝える。`runs show` は、`components.execute.model` と実際に使われたモデルが違えば冒頭で知らせる。
6. 最後の検証が失敗したまま全タスクが完了したら、完了の行で目立つように警告する。終了コードを 1 にするオプション `--require-verify` を足す。

**スキル（`agentflow-cli`）**

7. 次を足す: 再開時の `--max-iterations` は残りの分でよいこと。細かく分けるモデル（haiku など）ほど反復が増えること。途中の反復の検証の失敗は普通で、最後の反復の VERIFY を見ること。lint は警告では終了コードが 0 のことがあるので、警告でも失敗するオプションを付けること。タスクの model が `components.<c>.model` より優先されること。仕様まで目標文に書き切れる機械的な書き換えが向いていること。`todo.json` がリポジトリ全体の lint に掛かるときの回避策。

## 読むべきファイル

**反復と記録を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/common/loop.py`・`run_record.py`・`verify.py`・`git_step.py`・`todo.py`
- 読む: `workflow/agentflow/src/agentflow/runs.py` の `_verify_cell`・`show_run` 相当の表示部
- 読む: `workflow/agentflow/src/agentflow/workflows/todo_detail_runner/prompts.py`・`todo_detail_runner.py`、`workflows/todo_runner/todo_runner.py`

**設定と文書を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/src/agentflow/common/config.py` — 未知のキーの拒否と、settings が正の整数だけを受け付けること
- 読む: `workflow/agentflow/AGENTS.md` の「実行記録」「反復ごとのコミット」「反復ごとの検証」
- Grep: `dogfood/` in `workflow/agentflow/` — 接頭辞を前提にした記述・判定

**スキルを確認するため（優先度: 中）**

- 読む: `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md`

## 触るファイル

### 変更

- `workflow/agentflow/src/agentflow/common/` — `loop.py`・`run_record.py`・`git_step.py`・`config.py`・`cli.py`（と各テスト）
- `workflow/agentflow/src/agentflow/runs.py`・`test_runs.py`・`test_cli.py`
- `workflow/agentflow/src/agentflow/workflows/todo_detail_runner/prompts.py`・`todo_detail_runner.py`、`workflows/todo_runner/todo_runner.py`（と各テスト）
- `workflow/agentflow/config.example.toml`・`pyproject.toml`（マイナーを上げる）
- `workflow/agentflow/AGENTS.md`、`src/agentflow/common/AGENTS.md`、各ワークフローの `AGENTS.md`
- `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md`
- `workflow/docs/coding-conventions.md`・`workflow/.claude/skills/agentflow-dogfood/SKILL.md` — `dogfood/` だけを前提にした記述

## 決定事項・注意点／落とし穴

- **`todo.json` の置き場所は変えない**（FB の②）。`todo_runner` ではエージェント自身が `todo.json` を書き、多くのコアは作業フォルダの外への書き込みを許さない。外へ出すには全コアの権限設定を変える必要がある。スキルには、lint の対象から `todo.json`・`NEXT.md`・`RESULT.json` を外す回避策を書く。Biome での外し方は実物で確かめてから書く。
- **終了コードの既定は変えない**。`all_done` と 0 を前提に使っているスクリプトがありうる。`--require-verify` でも `stop_reason` は `all_done` のままにし、`--verify` なしで付けたら起動時に断る。
- **全タスクが完了済みの状態で起動し直しても 0 に化けないようにする**。今は `prepare` が `finished()` で 0 を返し、検証せずに終わる。`--require-verify` のときは、起動時点で全完了でも検証を 1 回走らせて終了コードを決める。`test_loop.py` で確かめる。
- 2 の「直前の run」は、同じログディレクトリの記録から `workdir` の実パスとワークフローが一致し、`stop_reason` が `all_done` 以外の最新のものを選ぶ。見つからなければ何も書かない。古い記録には項目が無いので、読む側は無くても動くようにする。
- 4 は `config.toml` に省略可能な表 `[git]` を新設し、`commit_branch_prefixes`（文字列の配列、既定 `["dogfood/"]`）を置く。ワークフロー直下の設定は必須の正の整数しか受け付けないため。空の配列・空文字は拒む（全ブランチで動いてしまう）。値は `run_loop` から `check_commit_ready` へ渡す。旧版の agentflow はこの表を未知のキーとして拒否するので、docs に書く。
- 5 の比較には設定上の execute のモデルが要るが、今の `meta.json` は最初に使ったモデルしか残さない。起動時に解決したモデルを別の項目で記録する。`--model` で上書きした実行では知らせない。
- 5 のプロンプト変更は、モデルの実際の振る舞いを単体テストでは確かめられない。実 API での確認（haiku で 1 回）は課金があるので、ユーザーに確かめてから行う。行わなければ完了記録に「未確認」と書く。
- 3 で変えるのは失敗の表示だけ。成功時の最終行（テスト件数など）は残す。`verify.json` の `commands` から作る。`commands` が無い古い記録では、今までどおり最終行を出す。
- スキルにはオプションの一覧を転記しない（正本は `--help`）という既存の方針を守る。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`（このステップ）: 接頭辞の設定・`--require-verify`・run の結び付け・VERIFY 列の中身
- `agentflow-cli` の `SKILL.md`（このステップ）: `meta.version` を上げる

## 進め方

- **実行主体**: メイン、または `workflow` だけを触るサブエージェント 1 体。決定事項の変更はメインが判断する。
- **TODO化**: (1) 停止時の表示と run の結び付け（1・2）、(2) 検証まわり（3・6）、(3) 接頭辞（4）、(4) planner の model（5）、(5) スキル（7）、の 5 TODO。

## 実行中に判明した変更

- `configured_models` を記録するのは todo_detail_runner だけにした（todo_runner はタスクに model を持たない）。詳細は [progress/06-implementation-notes.md](progress/06-implementation-notes.md)。
- 計画に加えて、`runs show` も「最後の検証が失敗したまま all_done」を表の下で警告する。`--require-verify` で起動時点の全完了を検証した結果は、その回の `iterations/01/` に `stop.json` と並べて `verify.json` に残す。
- `workflow/docs/coding-conventions.md` は変えていない（`dogfood/` への言及はドッグフーディングの worktree の話で、接頭辞の設定とは関係ない）。`agentflow-dogfood` の SKILL.md は 1 文直し、`meta.version` を 1.0.3 にした。
- 5 のプロンプト変更の実 API での確認（haiku）は、ユーザーの判断で行っていない（未確認）。
