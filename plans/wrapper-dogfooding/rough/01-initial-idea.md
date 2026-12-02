---
type: Rough Plan
status: promoted
---

# 元の依頼（2026-12-02）

`workflow/wrapper` のドッグフーディング・改善フローを回すスキルを `workflow/.claude/skills` に作りたい。

- まずは `wrapper/workflows/todo_runner` か `todo_detail_runner` のどちらかを対象にする
- このリポジトリ専用。アンブレラ（`/Users/seiwan/C/AI`）の一元管理（`registry/ai-tools.yaml`）には載せない
- このリポジトリのコード（wrapper 自身も含む）を実際に修正・改善させる中で、ワークフローの改善点を見つけていく
- 実行記録を後から追える工夫が要る（実行 ID からログを引けるなど）
- エージェントはテストしやすいものでよいが、特になければ Claude か Codex。実験には安いモデルを使う
- 必要なスキルは skill-tools でこのリポジトリ用にインストールしてよい
- サイクルを回しやすくする機能をワークフローに足してよい（例: ステップの間にコミットステップを挟み、差分があれば強制コミットして、ステップごとの記録を正確に追えるようにする）

---

# 現状の把握（調査メモ）

| 項目                               | 現状                                                                                                                                        | ドッグフーディングでの問題                                                                                                                                                                              |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 実行ログ                           | `wrapper/logs/agent.jsonl` に 1 呼び出し 1 行（gitignore 済み）。`ts` / `workflow` / `component` / `session_id` / `usage` / `cost_usd` など | **実行 ID（1 回のワークフロー起動）と反復番号が無い**。同時刻の別実行と混ざる（実例: 2026-11-26T15:14:10 に todo_runner と todo_detail_runner の行が並んでいる）。`workdir`・目標・Git の状態も残らない |
| エージェントの発話・ツール呼び出し | `AgentEvent` は `print_event` で標準出力に出るだけ                                                                                          | 後から「何をしようとして失敗したか」を追えない                                                                                                                                                          |
| todo.json / NEXT.md                | 作業ディレクトリに置き、NEXT.md は読んだら空にする                                                                                          | 反復ごとの状態の移り変わりが残らない                                                                                                                                                                    |
| シェル                             | エージェントには見せない（claude）／読み取り専用に限定（codex）                                                                             | **エージェントがテストを実行できない**。コードを直しても検証はアプリか人がやるしかない                                                                                                                  |
| 作業ディレクトリ                   | `--workdir`（既定 `./todo_workspace`）。todo.json などもそこに作る                                                                          | リポジトリそのものを workdir にすると todo.json / NEXT.md / RESULT.json がコードに混ざる。動いている wrapper 自身のコードを書き換えることにもなる                                                       |
| Git                                | ワークフローは Git を一切扱わない                                                                                                           | 反復ごとの差分が分からない                                                                                                                                                                              |

`todo_runner` は 248 行・コンポーネント 1 つ（`worker`）で、todo.json はエージェントが直接書く。`todo_detail_runner` は 271 行＋`todo_state.py` / `result.py` / `prompts.py`、コンポーネント 3 つ（plan / execute / split）。todo.json はアプリが持ち、RESULT.json で結果を受け取る。

---

# 方針（案）

## 全体像

```
[Claude Code（オーケストレータ）+ スキル wrapper-dogfood]
   │ 1. 改善ネタを選ぶ（backlog / 前回の findings）
   │ 2. git worktree を切る（dogfood/<run_id> ブランチ）
   │ 3. 安定版の wrapper（メインのチェックアウト）で todo_runner を起動
   │      workdir = worktree、モデル = haiku など安いもの
   │      反復ごとに: エージェント → [verify ステップ] → [commit ステップ]
   │ 4. `runs show <run_id>` で記録を読む（ログ・イベント・コミット・検証結果）
   │ 5. 評価して findings を書く（ワークフローの欠陥 / プロンプト / コア / 課題が難しすぎた）
   │ 6. worktree の成果を取り込む or 捨てる
   └ 7. findings を次の改善ネタにする（wrapper 自身の改善も含む → 1 へ）
```

- 動かす wrapper（安定版）と、直される wrapper（worktree）を分ける。自分自身を直すときもこの分け方で安全に回せる
- 改善は 2 段階になる。①ワークフローが課題を解けたか（成果物）②ワークフローに何が足りなかったか（findings）。スキルの主目的は②

## 対象: まず `todo_runner`（推奨）

- 構成が小さく、失敗したときの原因（プロンプト / ループ / コア）を切り分けやすい
- 下の追加機能（run_id・イベント記録・verify・commit）は `common/loop.py` / `common/run.py` に入れるので、`todo_detail_runner` にもそのまま効く。2 本目として後で広げる
- 迷い: `todo_detail_runner` のほうが「タスクごとにモデルを変えて安く回す」実験に向き、RESULT.json の契約など直すべき点も多そう。ただ最初の対象にすると、findings がワークフロー固有の問題なのか共通層の問題なのか分けにくくなる

## エージェント・モデル

- 既定は Claude の `haiku`。実 API で確認済みで `cost_usd` が取れる（実測で 1 反復 $0.02〜0.05 程度）。予算の上限は `limits.claude.max_budget_usd` で掛けられる
- 比較用に Codex の安いモデル（`config.toml` にエイリアスを足す）。こちらは `cost_usd` が null なので、トークン数で比べる
- `config.toml` に dogfood 用の上限（`max_iterations` を小さめ、`max_budget_usd`）を置く。スキルからは `--model` で切り替える

---

# ワークフローに足す機能（候補）

優先度順。1〜3 が無いとサイクルの記録が成り立たないので必須。

## 1. 実行 ID と実行ディレクトリ（必須）

- ワークフロー起動ごとに `run_id` を振る（例: `20261202-153012-todo_runner-a1b2`。時刻順に並び、ワークフロー名が見える形）
- `agent.jsonl` の各行に `run_id` / `iteration` / `workdir` を足す（`run_log.build_record` と `run_loop` → `run_agent` の引数）
- `logs/runs/<run_id>/` を作る
  - `meta.json` — 目標、CLI 引数、解決したモデル、config.toml のハッシュ（中身の写しは秘密情報が無いことを確かめてから）、開始時の `HEAD`、終了コードと終了理由、合計コスト・トークン
  - `events.jsonl` — `AgentEvent` を全部（反復番号つき）。`print_event` と並べて書く `on_event` を `run_loop` 側で包む
  - `iterations/<NN>/` — 開始時の todo.json・NEXT.md の写し、`RESULT.json`（detail のとき）、verify の出力、コミットハッシュ
- 起動時に `run_id` とログの場所を表示し、終了時にも要約を 1 行で表示する（スキルがそこから拾える）
- 旧ログとの互換: 既存の 51 行は `run_id` を持たない。読む側（下の `runs` CLI）は欠けていても動くようにする

## 2. 記録を引く CLI `runs`（必須）

- `uv run python -m common.runs list` / `show <run_id>` / `show <run_id> --iteration 3 --events`（置き場所・名前は要検討。ワークフローではないので `wrapper/tools/` か `common/`）
- `show` で出すもの: 反復ごとのコンポーネント・モデル・outcome・コスト・ターン数、コミットハッシュと `--stat`、verify の結果、`session_id`
- `session_id` から各コアのネイティブログへたどる方法を案内する（Claude SDK のトランスクリプトが残るか要確認。codex は `ephemeral=True` なので残らない可能性が高い）
- スキルはこの CLI だけを読めばよい形にする（jsonl を直接 grep させない）

## 3. コミットステップ（必須寄り）

- 反復のあと、workdir が Git のワークツリーで差分があれば強制コミットする
  - メッセージ: `dogfood(<workflow>): iter <N> <タスク名>` ＋ トレーラ `Run-Id:` / `Iteration:` / `Component:` / `Model:` / `Outcome:`
  - → `git log --grep "Run-Id: <id>"` で、実行 ID からコミットをたどれる。逆に、コミットから実行ログもたどれる
- todo.json / NEXT.md / RESULT.json はコミットしない（実行ディレクトリに写しを残す）。worktree の `.git/info/exclude` に入れるか、状態ファイルの置き場を分ける（下の 5）
- エージェントが異常終了した回や違反があった回もコミットする（トレーラの `Outcome:` で区別）。失敗の差分こそ見たいので
- 設定: `[workflows.<wf>.steps] commit = true` か CLI の `--commit`。既定は無効（今の使い方を変えない）
- 迷い: この repo には lefthook の pre-commit がある。dogfood ブランチでのコミットは `--no-verify` にするか。hook を通すとコミットが失敗し、記録が抜ける。案: `--no-verify` でコミットし、hook（lint 相当）は verify ステップ側で走らせて結果を記録する

## 4. verify ステップ（推奨）

- エージェントはテストを実行できないので、アプリが反復ごとに設定したコマンドを実行する（例: `uv run pytest workflow/wrapper -q -x`）
- 結果（終了コード・出力の末尾）を実行ディレクトリに保存し、**失敗したら出力の末尾を次の反復のプロンプトに入れる**（NEXT.md と同じ枠で「前回の検証結果」として）
- 前進判定に使うかは要検討（「完了数が増えた かつ verify が通った」を前進にする、など）。最初は記録とプロンプトへの注入だけにする
- コマンドはエージェントではなくアプリ（人が書いた設定）が実行するので、シェルを見せない方針は崩れない

## 5. 状態ファイルの置き場を分ける（推奨）

- `--state-dir` を足し、todo.json / NEXT.md / RESULT.json をコードの workdir の外（例: `logs/runs/<run_id>/state/`）に置けるようにする
- ただし、エージェントは workdir の外を読み書きできない（各コアのサンドボックスやプロンプトの縛り）。`todo_detail_runner` はアプリが todo.json を持つので分けやすい。`todo_runner` はエージェントが todo.json を直接書くので、workdir の中に置くしかない → `.dogfood/` のような workdir 内のサブフォルダに置き、exclude する案が現実的
- 3 の exclude で足りるなら後回しにする

## 6. その他（あとで）

- 反復ごとのコスト上限をワークフロー全体に掛ける（`max_total_cost_usd`）。安いモデルでも暴走を止めたい
- `--resume <run_id>`（中断した実行を、同じ worktree・todo.json から再開）
- 実行の最後に、エージェント自身に「やりにくかった点」を書かせる振り返り反復（findings の材料。ただし安いモデルの自己申告は当てにならないので、補助として扱う）

---

# スキル `wrapper-dogfood`（`workflow/.claude/skills/wrapper-dogfood/`）

## 中身（案）

- `SKILL.md` — 上の 1〜7 の手順。どのステップで何を見るか、findings の分類、止める条件（予算・回数）
- `scripts/start.sh`（または py）— worktree の作成、`run_id` の受け渡し、ワークフローの起動を 1 コマンドにまとめる
- `references/findings-template.md` — findings の書式（run_id、目標、結果、分類、根拠のコミットや反復、改善案）
- `references/task-ideas.md` — 改善ネタの選び方。安いモデルで 1 実行（数反復・数十セント）に収まる粒度の例: docstring・README の食い違いの修正、小さなテストの追加、エラーメッセージの改善、他パッケージ（automation / issue-to-pr）の小さなリファクタ

## findings と backlog の置き場

- 案 A: `wrapper/dogfood/`（Git 管理）に `backlog.md`（改善ネタ）と `findings/<run_id>.md`。実行ログ本体（`logs/`）は gitignore のままで、findings から run_id で指す
- 案 B: findings はプラン（`plans/`）か GitHub ISSUE にする。ISSUE にすると automation の github_issue トリガー → issue-to-pr とつながる（将来、改善ネタの投入を自動にできる）
- 最初は A で始め、回り始めたら B の ISSUE 連携を考える

## サイクルの終わり方

- 成果物（worktree のコミット）は、Claude Code がレビューして良ければ squash してメインのブランチに取り込む。だめなら捨てる。どちらでも findings は残す
- 取り込み時のコミットメッセージに `Dogfood-Run: <run_id>` を入れ、実行記録へたどれるようにする

## 入れるスキル（skill-tools でこのリポジトリに）

カタログ（`skill-tools list-skills`）にあり、役に立ちそうなもの。インストールは詳細プランで決める。

| スキル                                            | 使い道                                              |
| ------------------------------------------------- | --------------------------------------------------- |
| `writing-skill`（または `writing-skill-complex`） | `wrapper-dogfood` スキル自体を書く                  |
| `claude-logs-investigate` / `codex-logs`          | `session_id` からネイティブのトランスクリプトを追う |
| `parallel-agent-worktree`                         | worktree の切り方・片付け                           |
| `systematic-debugging`                            | 失敗した実行の原因の切り分け                        |
| `review`                                          | worktree の成果物をレビューして取り込むか決める     |

既にある `committing`（lefthook 下のコミット・サブモジュールの 2 段コミット）は、取り込み時にそのまま使う。

※ `skill-tools search` は `OPENROUTER_API_KEY` が無く使えなかったので、`list-skills` の名前から選んだ。中身は未確認。

---

# 未解決の疑問

1. 対象は `todo_runner` で始めてよいか（推奨はこちら）
2. コミットステップで lefthook を飛ばす（`--no-verify`）のを許すか
3. findings の置き場は `wrapper/dogfood/`（Git 管理）でよいか。ISSUE 連携はあとでよいか
4. `runs` CLI の置き場所（`wrapper/common/runs.py` で `python -m` か、`wrapper/tools/runs.py` か）
5. Claude SDK を `setting_sources=[]` で動かしたとき、`~/.claude/projects` にトランスクリプトが残るか（残るなら `session_id` から全文をたどれ、`events.jsonl` は要約だけでよくなる）
6. worktree の置き場所（`../.worktrees/` か scratch か）。アンブレラの venv（`uv run`）が worktree からも使えるか
7. 1 サイクルの予算の目安（例: 1 実行 $0.5、1 日 $3）

# 詳細プランへの分け方（見込み）

1. 実行 ID・実行ディレクトリ・イベント記録（common）
2. `runs` CLI
3. コミットステップ
4. verify ステップ（＋プロンプトへの注入）
5. スキル `wrapper-dogfood` と補助スクリプト・スキルのインストール
6. 1 回目のドッグフーディング（todo_runner × haiku）を回し、findings を元にプランを直す
