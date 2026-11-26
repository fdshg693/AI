---
type: Plan Step
status: implementing-done
---

# Step 2: todo.json と NEXT.md の処理を common に移す

## やること

todo_runner と todo_detail_runner に同じ形で 2 つずつある「todo.json の読み込み・完了数・全完了の判定」と「NEXT.md の読み取りと消去」を `common/` に移す。中身は変えず、置き場所だけを変える。

## 読むべきファイル・実行推奨Grep

**重複の範囲を確かめるため（優先度: 高）**

- 読む: `workflow/wrapper/workflows/todo_runner/todo_runner.py` — `load_todo_state` / `count_done` / `is_all_done` / `read_and_clear_handoff` と定数 `TODO_FILE` / `NEXT_FILE`
- 読む: `workflow/wrapper/workflows/todo_detail_runner/todo_state.py` — 同名の関数と、detail 固有の関数（`normalize_detail`・`apply_*`・`save_todo`・`format_tasks`）との境目
- 読む: `workflow/wrapper/workflows/todo_detail_runner/result.py` — `read_and_clear_handoff`
- Grep: `TODO_FILE|NEXT_FILE|load_todo_state|read_and_clear_handoff`（`workflow/wrapper` 全体）— 使っている箇所をすべて洗い出す

**import の仕組みを確かめるため（優先度: 中）**

- 読む: `workflow/wrapper/workflows/todo_detail_runner/constants.py` と各フォルダの `_paths.py` — `common` とフォルダ内モジュールの import 経路

## 触るファイル

### 新規

- `workflow/wrapper/common/todo.py` — todo.json の読み込み・完了数・全完了の判定と `TODO_FILE`
- `workflow/wrapper/common/handoff.py` — NEXT.md の読み取りと消去と `NEXT_FILE`
- `workflow/wrapper/common/test_todo.py` / `test_handoff.py` — 未作成・壊れた JSON・tasks 無し・空リスト・全完了・NEXT.md 無し

### 変更

- `workflow/wrapper/workflows/todo_runner/todo_runner.py` — 重複した関数を消して `common` から import する
- `workflow/wrapper/workflows/todo_detail_runner/todo_detail_runner.py` — 移した関数を `common` から直接 import する
- `workflow/wrapper/workflows/todo_detail_runner/todo_state.py` / `result.py` / `constants.py` — 同上。テストが import している名前は再公開して残す
- `workflow/wrapper/common/AGENTS.md` / `workflow/wrapper/AGENTS.md`「構成と依存の向き」 — common のファイル一覧に 2 ファイルを追記
- `workflow/wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md` — 「ファイル」の説明を移した後の中身に合わせる

## 決定事項・注意点／落とし穴

| 決定                                                                                           | 理由                                                                                                                 |
| ---------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `save_todo` と `format_tasks` は todo_detail_runner に残す                                     | todo_detail_runner しか使っていない（todo.json をアプリが書くのはこちらだけ。表示も detail・model を含む固有の形式） |
| 既存テストが import している名前（`todo_detail_runner` の `__all__` など）は消さずに再公開する | テストを変えずに通すことを、移しただけで中身が変わっていない証拠にする                                               |
| 移す前に、2 か所の実装が本当に同じかを差分で確かめる                                           | 片方だけに入った修正があれば、どちらを正とするかをここで決めてプランに追記する                                       |

- `common` は workflows を import しない（`common/AGENTS.md` の決まり）。移す関数がワークフロー固有の定数に依存していないことを確かめる。

## ルール更新ポイント

- `workflow/wrapper/common/AGENTS.md`「ファイル」と `workflow/wrapper/AGENTS.md`「構成と依存の向き」: `todo.py` / `handoff.py` の一行説明を追記する
- `workflow/wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md`「ファイル」: 「todo.json の読み書き」「NEXT.md の読み書き」などの説明を、common に移した後の中身に直す

## 進め方

- **実行主体**: メインのエージェントが進める（移すだけで、判断はほぼない）。
- **TODO化**: ステップ全体で 1 項目・1 コミット。

## 計画との差分

- `todo_detail_runner.py` も変更対象に加え、共通関数の呼び出し元から直接 import した。`todo_state.load_todo_state` は既存テスト用に再公開した。
