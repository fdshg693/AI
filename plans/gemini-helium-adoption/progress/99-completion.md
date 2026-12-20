# 完了記録（2026-12-20）

## 完了範囲

Step 1〜3 のすべて。Step 1 の根拠は [01-comparison.md](01-comparison.md)。Step 3 では役割の下限を 32 / 42 / 56 にし、`evaluated`・`exception`・`note`・`reviewed_at` と `model-selection.md` を直した。

## Step 3 の検証結果

- 着手時に Models API と `openrouter-models compare`（入力・出力の 2 軸）を取り直した。指数はプランの表と全モデルで一致した。
- 写し直しで指数以外に変わったのは、`deepseek-v4.1-flash` の出力単価（0.46 → 0.60）と `claude-sonnet-5-5` の Pareto（なし）だけ。
- `just models-check`: 終了コード 0、警告なし。
- `just models-refresh-report`: 要見直しなし、採用モデルの値の変化なし。
- daily の出力単価軸の最安は `minimax/minimax-m4`（43、$3.1）で、未採用。下限を 42 にしたことで候補に入った。採否は入力単価軸で決めるので、要見直しには数えられない。
- 下限の数値の写しは、`models.yaml` と `model-selection.md` のほかには無い（テストの値は架空の設定）。
- ラベル `model-refresh` の open の issue は無い。

## 計画との差分

Step 3 は差分なし。

## 後片付け

[classify-rollup-cleanup.md](../../classify-rollup-cleanup.md) がこのプランに依存しているので、それが終わるまでフォルダを残す。
