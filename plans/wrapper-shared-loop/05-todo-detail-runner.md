---
type: Plan Step
status: implementing-done
---

# Step 5: todo_detail_runner を骨組みの上に載せ替える

## やること

todo_detail_runner の `run()` を、`common/loop.py` の骨組みに渡すだけにする。todo_detail_runner に残すのは次のもの。

- 回の準備: todo.json の検証（壊れている・model が不正なら中断）、対象タスクとコンポーネント（plan / execute / split）とモデルの決定（決められなければ中断）、プロンプトの組み立て、RESULT.json の消去、TODO と対象の表示
- 実行後の処理: RESULT.json の読み込みと消去、todo.json を書き換えたときの扱い（結果を捨てる）、結果の適用、更新後の表示
- 前進の判定（done 数が増えた、または split・plan が適用された）

## 読むべきファイル・実行推奨Grep

**振る舞いを変えないため（優先度: 高）**

- 読む: `workflow/wrapper/workflows/todo_detail_runner/test_todo_detail_runner.py` の後半（ループのテスト）と Step 01 の `test_output.py`
- 読む: `workflow/wrapper/workflows/todo_detail_runner/todo_detail_runner.py` の `run()` — 表示の順序と、前回の done 数の扱い

## 触るファイル

### 変更

- `workflow/wrapper/workflows/todo_detail_runner/todo_detail_runner.py` — `run()` の反復部分を骨組みに置き換える。`run()` の引数・`main()`・`__all__` は変えない
- `workflow/wrapper/workflows/todo_detail_runner/AGENTS.md` — 「ファイル」の説明を骨組みを使う形に直す

## 決定事項・注意点／落とし穴

| 決定                                                                                                 | 理由                                                             |
| ---------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------- |
| 既存テストと Step 01 のテストは変えない                                                              | テストが変更なしで通ることを、振る舞いが変わっていない証拠にする |
| 「todo.json が壊れている」「model が不正」「モデルを決められない」は、回の準備から「中断」として返す | todo_runner には無い中断なので、骨組みには入れない               |

- 表示の順序（現在の TODO → 対象 → 実行 → 更新後の TODO → outcome）を崩さないこと。Step 01 の出力の固定テストで確かめる。

## ルール更新ポイント

- `workflow/wrapper/workflows/todo_detail_runner/AGENTS.md`「ファイル」: `todo_detail_runner.py` の説明を直す（このステップで行う）

## 進め方

- **実行主体**: メインのエージェントが進める。
- **TODO化**: ステップ全体で 1 項目・1 コミット。
