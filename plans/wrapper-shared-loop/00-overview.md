---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01 載せ替えの前に、今の振る舞いを固定するテストを足す](01-safety-net-tests.md)
- [x] [02 todo.json と NEXT.md の処理を common に移す](02-common-todo-handoff.md)
- [x] [03 反復の骨組みを common に作る](03-common-loop.md)
- [x] [04 todo_runner を骨組みの上に載せ替える](04-todo-runner.md)
- [x] [05 todo_detail_runner を骨組みの上に載せ替える](05-todo-detail-runner.md)
- [x] [06 機能の置き場所を規約に書く](06-docs.md)

# wrapper のワークフロー共通化

## 要件

- `workflow/wrapper/workflows/` の 3 ワークフロー（minimal_agent / todo_runner / todo_detail_runner）は、最小構成で動くことの確認と、バリエーションを増やすために分けている。この分け方は残す。
- 今は、反復の処理（上限回数・全完了の判定・停滞の検出・異常終了の扱い）と todo.json・NEXT.md の読み書きが、todo_runner と todo_detail_runner に複製されている。そのため上流に機能を足すと、下流の全ワークフローを直すことになる。
- 共通の部分を `common/` の 1 か所にまとめ、ワークフローには他と違う部分だけを残す。上流の変更は 1 か所を直せば全ワークフローに反映される状態にする。
- 外から見た動き（終了コード・標準出力のメッセージ・CLI 引数・`config.toml` の形式）は変えない。

## 実装ステップ

| 順序 | 作業                                                             | 完了条件                                                              |
| ---- | ---------------------------------------------------------------- | --------------------------------------------------------------------- |
| 01   | 今の標準出力を固定するテストと、全ワークフロー共通のテストを足す | 今のコードで新しいテストがすべて通る                                  |
| 02   | todo.json・NEXT.md の読み書きを `common/` に移す                 | 2 ワークフローの重複した関数が消え、全テストが変更なしで通る          |
| 03   | 反復の骨組み `common/loop.py` を作る                             | 骨組み単体のテストが通る（ワークフローはまだ使わない）                |
| 04   | todo_runner を骨組みの上に載せ替える                             | Step 01 のテストを含む全テストが変更なしで通る                        |
| 05   | todo_detail_runner を骨組みの上に載せ替える                      | 同上                                                                  |
| 06   | 機能の置き場所を規約に書く                                       | `wrapper/AGENTS.md` に反映し、全テストと了承を得た実 API 確認を終える |

## 主要な決定事項

| 決定                                                                                                                                                    | 理由                                                                                                                                                                              |
| ------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| ワークフローを親子関係にせず、`common/` の部品を使う横並びの関係にする                                                                                  | 親子関係のままでは上流の変更が下流に広がる。横並びなら変更は `common/` の 1 か所で済む                                                                                            |
| 3 ワークフローは統合しない（1 つにまとめてモードで切り替える形にはしない）                                                                              | 最小構成で動くことを確かめる手段がなくなる。minimal_agent は `common/run.py` を、todo_runner は `common/loop.py` を、一番薄く使う確認役として残す                                 |
| 共通にするのは、2 つ以上のワークフローで実際に同じになっているものだけ                                                                                  | todo.json を誰が書くか（todo_runner はエージェント、todo_detail_runner はアプリ）、detail・split・RESULT.json、モデルを決められないときの文言（3 つで違う）は各ワークフローに残す |
| 載せ替えの前に、標準出力の全体を固定するテストを足す（Step 01）                                                                                         | 今のテストは終了コードと FakeCore に渡った引数しか見ておらず、出力が変わっても検出できない                                                                                        |
| `run()` の引数（`max_iterations` / `max_turns` / `max_stagnant` など）と `main()` は、このプランでは変えない。設定の既定値の解決だけを `common/` に移す | 引数を変えると既存テストも変える必要があり、振る舞いが変わっていないことの証拠を失う。引数をまとめる型の導入は、このプランの完了後に別のプランで検討する                          |

## 変更/新規ファイル一覧

（パスは `workflow/wrapper/` からの相対。各ファイルの役割は各ステップを参照）

### 新規

- `common/todo.py` / `common/handoff.py` / `common/loop.py`
- `common/test_todo.py` / `common/test_handoff.py` / `common/test_loop.py`
- `workflows/conftest.py` / `workflows/test_contract.py`
- `workflows/todo_runner/test_output.py` / `workflows/todo_detail_runner/test_output.py`

### 変更

- `workflows/todo_runner/todo_runner.py`
- `workflows/todo_detail_runner/todo_detail_runner.py` / `todo_state.py` / `result.py` / `constants.py`
- `AGENTS.md` / `common/AGENTS.md` / `workflows/AGENTS.md`
- `workflows/todo_runner/AGENTS.md` / `workflows/todo_detail_runner/AGENTS.md`

## ルール更新ポイント

- `workflow/wrapper/AGENTS.md`
  - 「構成と依存の向き」の common のファイル一覧（Step 02・03）
  - 「ワークフローの書き方」に、反復するワークフローは骨組みを使うことと機能の置き場所（Step 06）
- `workflow/wrapper/common/AGENTS.md`「ファイル」（Step 02・03）
- `workflow/wrapper/workflows/AGENTS.md`「ワークフローを足すとき」に、共通テストへの登録（Step 01）
- `workflow/wrapper/workflows/todo_runner/AGENTS.md` / `todo_detail_runner/AGENTS.md`「ファイル」の説明（Step 02・04・05）

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO・1 コミットにする（`workflow/` はサブモジュールなので 2 段階コミット）。各ステップの実行主体は各ステップファイルに書く。

## 計画との差分

- 共通モジュール一覧と契約テストへの登録手順は Step 1〜3 で反映した。Step 6 の更新先と検証条件を詳細計画に合わせて実装ステップ表に反映した。
