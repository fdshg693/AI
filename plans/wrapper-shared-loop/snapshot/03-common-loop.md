---
type: Plan Step
status: ready
---

# Step 3: 反復の骨組みを common に作る

## やること

todo_runner と todo_detail_runner に複製されている反復の処理を、`common/loop.py` の骨組みとして 1 つにする。このステップではワークフローはまだ骨組みを使わない。

骨組みが受け持つこと:

- 上限回数までの繰り返しと、上限に達したときの中断
- `run_agent()` の実行と、エージェントが異常終了したときの中断
- 停滞の検出（前進しない回が設定回数続いたら中断）
- 設定（`config.toml` の `max_iterations` / `max_stagnant`）と CLI 引数から上限値を決めること。今は 2 ワークフローに同じ処理がある

ワークフローから受け取るもの（3 つ）:

- **回の準備**: 毎回の冒頭に呼ぶ。「終了（終了コード 0）」「中断（終了コード 1）」「この内容で呼ぶ」のどれかを返す。呼ぶ内容には、使うモデル（解決済み）・プロンプト・システムプロンプト・アクセス権・保護するファイルを含める。todo_detail_runner は回ごとにモデルとコンポーネントが変わるため、毎回返す
- **実行後の処理**: エージェントが正常に終わった回に、実行結果（`AgentResult`）を受け取る。todo_detail_runner はここで RESULT.json の読み込み・違反の扱い・結果の適用・更新後の表示をする
- **前進の判定**: 実行後の処理の結果をもとに、その回に前進したかを返す

## 読むべきファイル・実行推奨Grep

**骨組みに移す処理を確かめるため（優先度: 高）**

- 読む: `workflow/wrapper/workflows/todo_runner/todo_runner.py` の `run()` — ループ・停滞検出・中断メッセージ
- 読む: `workflow/wrapper/workflows/todo_detail_runner/todo_detail_runner.py` の `run()` — 同上と、todo_runner との違い（中断の種類・前進の判定・表示の順序）
- 読む: `workflow/wrapper/common/run.py` — `run_agent()` の引数と戻り値（`status` / `terminal_reason` / `violations`）

**テストの書き方を確かめるため（優先度: 中）**

- 読む: `workflow/wrapper/common/test_run.py` と `common/fake_core.py` — FakeCore を使った実 API なしのテストの組み立て方

## 触るファイル

### 新規

- `workflow/wrapper/common/loop.py` — 反復の骨組みと上限値の決定
- `workflow/wrapper/common/test_loop.py` — 終了・中断・異常終了・停滞・上限・前進でカウントが戻る、をワークフロー抜きで確かめる

### 変更

- `workflow/wrapper/common/AGENTS.md` / `workflow/wrapper/AGENTS.md`「構成と依存の向き」 — common のファイル一覧に `loop.py` を追記

## 決定事項・注意点／落とし穴

| 決定 | 理由 |
| ---- | ---- |
| 骨組みはイテレーションの見出しや TODO の表示を出さない。表示はワークフローが回の準備・実行後の処理の中で出す | todo_detail_runner は「現在の TODO → 対象 → 実行 → 更新後の TODO → outcome」の順で出している。骨組みが見出しを出すと順序が崩れる |
| 前進の判定と、そのための前回の done 数はワークフローが持つ | 2 つの違いは「split・plan の適用も前進とみなすか」。どちらも前回の done 数を下げない点は同じだが、判定の材料（outcome）はワークフローにしかない |
| 全完了の判定は「回の準備」で行う（エージェントを呼ぶ前） | 今の順序。最後の回で全完了しても「上限に達しました」で終了コード 1 になる挙動を保つ |
| 中断メッセージの文言は今のものをそのまま使い、2 つで違う文言はワークフローから渡す | 停滞時は「タスクが完了しませんでした」と「前進しませんでした」で違う。Step 01 の出力の固定テストで確かめる |
| モデルを決められないときの処理は共通にしない | 文言が 3 ワークフローで違い（todo_detail_runner だけ反復の中で毎回呼び、「中断します。」が付く）、同じものではない |

## ルール更新ポイント

- `workflow/wrapper/common/AGENTS.md`「ファイル」と `workflow/wrapper/AGENTS.md`「構成と依存の向き」: `loop.py` の一行説明を追記する（このステップで行う）

## 進め方

- **実行主体**: メインのエージェントが進める。後続ステップすべての前提になるため委任しない。
- **TODO化**: ステップ全体で 1 項目・1 コミット。
