---
type: Plan Step
status: completed
---

# Step 4: backlog の 2 ネタでドッグフーディングを回す

## やること

- `wrapper-dogfood` スキルの 7 手順で 2 実行する。ネタと目標は backlog の 2 件を実態に合わせて書き直したもの:
  1. **issue-to-pr のプロンプトの組み立てのテスト**（`--verify-preset issue-to-pr`）— `issue_to_pr/prompts.py` は定数 `ISSUE_PROMPT` だけで、テストファイルが無い（空の本文は `agent.py:49` と `tests/test_agent.py` で済み）。新しい `issue-to-pr/tests/test_prompts.py` に、本文が `{x}` のような波括弧を含むとき・区切り行「--- ISSUE 本文ここまで ---」を含むとき・長い本文のときに、`ISSUE_PROMPT.format(...)` の結果に本文がそのまま入り番号とタイトルも入ることのテストを足す。`prompts.py` と `agent.py` は変えない
  2. **コミットの件名を「先頭のタスク名＋ほか N 件」にする**（`--verify-preset wrapper`）— 切り詰め（`git_step.py` の `SUBJECT_TASK_WIDTH = 60`）は済み。残りは件名の形と、全タスク名を本文に書くこと。件名の材料は `loop._commit` が `", ".join(titles)` で作って `build_message` に渡しているので、対象は `wrapper/common/git_step.py`・`loop.py` とそのテスト
- 記録を読むときは Step1〜3 の効果を findings に書く: 確認だけのタスクが作られなかったか（Step1）、最後の回が exit 0・all_done で空の反復の行が無いか（Step2）、DONE 列と警告・最後の NEXT.md・VERIFY の要約が評価に足りたか（Step3）。
- findings を 1 実行 1 ファイルで書き、取り込むかはユーザーに差分を見せて決める。backlog の 2 ネタを「済」に移し、新しい改善案を足す。

## 読むべきファイル

### 優先度高

- `.claude/skills/wrapper-dogfood/SKILL.md` と `references/task-ideas.md`・`references/findings-template.md`
- `wrapper/dogfood/backlog.md` と 1 周目の findings 2 件（比較の基準）

### 優先度中（目標の文を具体的にするため）

- `issue-to-pr/issue_to_pr/prompts.py`・`agent.py`・`tests/test_agent.py`
- `wrapper/common/git_step.py`（`build_message`・`SUBJECT_TASK_WIDTH`）・`test_git_step.py`、`wrapper/common/loop.py` の `_commit`

## 触るファイル

- 新規 `wrapper/dogfood/findings/<run_id>.md` ×2
- 変更 `wrapper/dogfood/backlog.md`
- 変更 `.claude/skills/wrapper-dogfood/SKILL.md`（手順 3 に新しい表示を見る観点）
- 取り込んだ場合: `issue-to-pr/tests/test_prompts.py`（新規）、`wrapper/common/git_step.py`・`loop.py`・`test_git_step.py`・`test_loop.py`（squash してコミット、本文に `Dogfood-Run: <run_id>`）

## 決定事項・注意点／落とし穴

- **課金を伴う**。実行の前にユーザーにネタと目安（1 実行 $0.5 以内）を確認する。2 実行まとめて確認してよいかもその場で聞く。
- 着手条件: Step1〜3 がメインのチェックアウトの HEAD にコミット済み（worktree は `--base HEAD` から作る。todo_runner 自体はメインのチェックアウトの `wrapper/` から起動されるので未コミットでも効くが、worktree のテストの基準がずれる）。
- issue-to-pr を先にする（wrapper 以外が題材のほうが、ワークフローの欠陥と直される側の変更が混ざらない）。ネタ 1 はテストファイルの新規作成なので差分が 0 にならない。
- ネタ 2 は wrapper 自身を直す。todo_runner はメインのチェックアウトから動くので、worktree での変更は実行中のコミットには効かない（混ざらない）。2 ファイル＋テストで、task-ideas の粒度の上限に近い。
- 止める条件はスキルのとおり（$0.5 超え・2 回続けて前進しない・記録が取れない）。記録が取れないときは Step2・3 の不具合なので、サイクルを止めて先に直す。
- 2 実行の findings を見て、次のプラン（コスト上限・`--resume`・検証失敗の扱いなど）の優先順位を backlog の並びで決め直す。

## ルール更新ポイント

- `.claude/skills/wrapper-dogfood/SKILL.md`: 手順 3 に DONE の警告・最後の NEXT.md・VERIFY の要約を見る観点。findings で手順の不足が出たらここで直す
- `wrapper/dogfood/backlog.md`: 済・新規のネタ

## 進め方

- メインのエージェントがスキルに従って進める。1 実行 = 1 TODO（起動 → 記録を読む → findings → 取り込み/破棄 → 片付け）、最後に backlog とスキルの更新で 1 TODO。失敗の原因が分からないときは systematic-debugging スキル。
