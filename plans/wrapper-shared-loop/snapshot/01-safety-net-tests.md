---
type: Plan Step
status: ready
---

# Step 1: 載せ替えの前に、今の振る舞いを固定するテストを足す

## やること

以降のステップで「外から見た動きが変わっていない」ことを確かめるテストを、コードを変える前に足す。

- **標準出力の固定**: todo_runner と todo_detail_runner について、完了・停滞・上限・異常終了・todo.json を書き換えた違反（todo_detail_runner のみ）の各シナリオの標準出力を全体ごと記録し、一致を確かめる。
- **全ワークフロー共通のテスト**: ワークフローを引数にした 1 本のテストで、全員が守ることを確かめる。上流に機能を足したら、ここに 1 行足すだけで全ワークフローが検査される。

| 確かめること | minimal_agent | todo_runner | todo_detail_runner |
| ------------ | ------------- | ----------- | ------------------ |
| エージェントが異常終了したら終了コード 1 | ✓ | ✓ | ✓ |
| `log_file` に実行ログが書かれる | ✓ | ✓ | ✓ |
| `run(cli_model=)` で指定したモデルが使われる | ✓ | ✓ | ✓ |
| `max_turns` が反映される | – | ✓ | ✓ |
| 停滞・上限で終了コード 1 | – | ✓ | ✓ |

## 読むべきファイル・実行推奨Grep

**テストの組み立て方をそろえるため（優先度: 高）**

- 読む: 3 ワークフローの `test_*.py` の `setup` / `go` 関数 — FakeCore と設定の作り方
- 読む: `workflow/wrapper/conftest.py` と各フォルダの `conftest.py` — `sys.path` の足し方

**出力の中身を確かめるため（優先度: 中）**

- 読む: `todo_runner.py` / `todo_detail_runner.py` の `print` — 固定する出力の範囲（作業ディレクトリなど実行ごとに変わる部分の扱い）

## 触るファイル

### 新規

- `workflow/wrapper/workflows/todo_runner/test_output.py` / `todo_detail_runner/test_output.py` — 標準出力を固定するテスト
- `workflow/wrapper/workflows/conftest.py` — 3 つのワークフローのフォルダを `sys.path` に足す
- `workflow/wrapper/workflows/test_contract.py` — 上の表のテスト

### 変更

- `workflow/wrapper/workflows/AGENTS.md` — 「ワークフローを足すとき」に、共通テストへの登録を追記

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| 共通テストの import は `workflows/conftest.py` で解決する | 各フォルダの `conftest.py` は、そのフォルダを集めたときにしか読まれない。`test_contract.py` だけを実行したときや、集める順序によって import に失敗する |
| 共通テストはワークフローの外から `run()` を呼び、内部の関数には触れない | 内部を作り替えても壊れないテストにするため |
| 出力の固定では、作業ディレクトリのパスなど実行ごとに変わる部分を置き換えてから比べる | `tmp_path` は毎回変わる |

- `minimal_agent.run()` は他の 2 つと引数の形が違う（`goal` / `workdir` が無い）。共通テストにはワークフローごとの呼び出し口を用意する。
- todo_detail_runner ではタスクの `model` が `cli_model` より優先される。`cli_model` を確かめる台本は model なしのタスクにする。
- 名前が衝突するのは各フォルダの `_paths` だけで、中身はどれも同じ。`workflows/conftest.py` で 3 フォルダを `sys.path` に足しても実害はない。
- 最後の回で全完了しても「上限に達しました」で終了コード 1 になる（全完了の判定は次の回の冒頭で行うため）。今の挙動なので、そのまま固定する。

## ルール更新ポイント

- `workflow/wrapper/workflows/AGENTS.md`「ワークフローを足すとき」: 共通テストに新しいワークフローを登録する（このステップで行う）

## 進め方

- **実行主体**: メインのエージェントが進める。
- **TODO化**: ステップ全体で 1 項目・1 コミット。今のコードで全テストが通ることを確かめてからコミットする。
