---
type: Plan Step
status: implementing-done
---

# Step 1: `--verify` があることをエージェントに伝える

## やること

- `--verify` が 1 つ以上あるとき、todo_runner / todo_detail_runner のシステムプロンプトに「各反復の後にアプリが次の検証コマンドを実行する（一覧）。失敗したら出力の末尾を次の反復のプロンプトに渡す。テストの実行・確認だけのタスクは作らない」を足す。
- 文は `common/verify.py` に関数として置き、2 つのワークフローから呼ぶ。`--verify` が無ければ何も足さない（今のプロンプトと一字一句同じ）。

## 読むべきファイル

### 優先度高（足す場所と既存の組み立て方）

- `wrapper/workflows/todo_runner/todo_runner.py` — `SYSTEM_PROMPT_TEMPLATE`（特に「制約」節の「シェルやコマンドは実行しない」）・`build_system_prompt`（L61〜115）と、`system_prompt` を作っている位置（L178。`verify` はこの関数の引数に来ている）
- `wrapper/workflows/todo_detail_runner/prompts.py` の `SYSTEM_PROMPT_TEMPLATE`・`build_system_prompt` と、`todo_detail_runner.py` L194 の呼び出し
- `wrapper/common/verify.py` の `failure_prompt`（文の書きぶり・置き場所の前例）

### 優先度中（テストと文書の前例）

- `rg -n "system_prompt" wrapper/workflows` — システムプロンプトを検査しているテスト
- `wrapper/workflows/test_contract.py` — ワークフローの共通の約束
- 両ワークフローの `AGENTS.md` の `--verify` の段落、`wrapper/AGENTS.md` の秘密情報の注意

## 触るファイル

- 変更 `wrapper/common/verify.py` — `verify_guidance(commands) -> str` 相当を足す
- 変更 `wrapper/common/test_verify.py` — 空のとき空文字、コマンドが一覧に入ること
- 変更 `wrapper/workflows/todo_runner/todo_runner.py` — `build_system_prompt` に verify を渡す
- 変更 `wrapper/workflows/todo_detail_runner/prompts.py`・`todo_detail_runner.py` — 同上
- 変更 両ワークフローのテスト — verify ありのときだけ文が入ること
- 変更 両ワークフローの `AGENTS.md`、`wrapper/AGENTS.md`、`.claude/skills/wrapper-dogfood/references/task-ideas.md`（ルール更新ポイント）
- 変更 `wrapper/dogfood/backlog.md` — 該当行を「済」へ

## 決定事項・注意点／落とし穴

- 既存の「制約」節（シェルやコマンドは実行しない）と矛盾しないよう、「だから検証はアプリが代わりにやる」という続きの形で書き、制約節の近くに置く。
- コマンドの一覧もプロンプトに入る。秘密情報の注意を「コマンドと出力」に広げる。
- 検証の**成功**を次の反復に伝えるかは入れない（backlog の「検証の失敗の扱い」と合わせて後で決める）。
- `build_system_prompt` の引数を増やすときは既定値を `()` にして、既存の呼び出しとテストを壊さない（どちらも今は `(workdir, tool_guidance="")`）。

## ルール更新ポイント

- `workflows/todo_runner/AGENTS.md`・`workflows/todo_detail_runner/AGENTS.md` の `--verify` の段落: システムプロンプトでも伝えることを一行
- `wrapper/AGENTS.md`: 「出力はプロンプトに入るので秘密情報を出すコマンドは渡さない」を「コマンドと出力」に
- `task-ideas.md`: 「書くなら『テストは検証コマンドが実行する』と添える」を、プロンプトがそれを伝えるようになった前提に直す（目標に「既存のテストが通ること」を書かない、は残す）

## 進め方

- メインのエージェントが直接実装する。1 TODO・1 コミット。アンブレラのルートで `uv run pytest workflow/wrapper` を通す。
