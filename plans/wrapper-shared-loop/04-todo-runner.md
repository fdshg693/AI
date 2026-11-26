---
type: Plan Step
status: implementing-done
---

# Step 4: todo_runner を骨組みの上に載せ替える

## やること

todo_runner の `run()` を、モデルを解決して `common/loop.py` の骨組みに渡すだけにする。todo_runner に残すのは次の 3 つ。

- プロンプト（システムプロンプトのテンプレートと毎回のプロンプト）
- 回の準備（todo.json が全完了なら終了、それ以外は NEXT.md を注入して呼ぶ。見出しの表示）
- 前進の判定（done 数が増えたか）

## 読むべきファイル・実行推奨Grep

**振る舞いを変えないため（優先度: 高）**

- 読む: `workflow/wrapper/workflows/todo_runner/test_todo_runner.py` と Step 01 の `test_output.py` — 何を確かめているか
- 読む: Step 03 で作った `workflow/wrapper/common/loop.py` — 骨組みに渡すものの形

## 触るファイル

### 変更

- `workflow/wrapper/workflows/todo_runner/todo_runner.py` — `run()` の反復部分を骨組みに置き換える。`run()` の引数と `main()` は変えない
- `workflow/wrapper/workflows/todo_runner/AGENTS.md` — 「ファイル」の `todo_runner.py` の説明（「TODO 検査…停滞検出」）を、骨組みを使う形に直す

## 決定事項・注意点／落とし穴

| 決定                                    | 理由                                                                       |
| --------------------------------------- | -------------------------------------------------------------------------- |
| 既存テストと Step 01 のテストは変えない | テストが変更なしで通ることを、振る舞いが変わっていない証拠にする           |
| `run()` の引数はそのまま残す            | 既存テストの呼び出し方を変えないため（wrapper の外からの呼び出し元は無い） |

## ルール更新ポイント

- `workflow/wrapper/workflows/todo_runner/AGENTS.md`「ファイル」: `todo_runner.py` の説明を直す（このステップで行う）

## 進め方

- **実行主体**: メインのエージェントが進める。
- **TODO化**: ステップ全体で 1 項目・1 コミット。
