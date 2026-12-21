# Step 3 実装メモ

## 整形との関係

- 生成物は `render_complete` の出力を Ruff で整形したもの。整形前と整形後を全 41 本で比べると、差分は空行の追加・削除だけだった（空行以外の差分は 0 件）。整形の前に行を数えると、整形後の行番号とずれる。
- `render_mapped` が整形前の各行の出どころ（`Origin`: 種類・元ファイル・元の行）を持ち、`map_formatted` が `difflib.SequenceMatcher` で整形後へ写す。一致しない部分の空行は順に組にし、余った空行は `build`、空行以外は `formatted`（元の行なし）にする。いまの生成物に `formatted` は 0 件。
- `--check` では一時ファイルを整形して比べるので、その整形結果から対応表を作り、`sourcemap.json` も比較する。

## 区間の作り方

- 連続する行のうち、種類と元ファイルが同じで元の行も連続するものを 1 区間にまとめる。インライン先から import を落とした所は元の行が飛ぶので、区間が分かれる。
- `remaining_source` を、元の行番号を返す `remaining_lines` の上に作り直した。前後の空行の落とし方は従来と同じで、生成物の `.py` は 1 バイトも変わらない。
- ファイルの大きさは約 180 KB（41 本の `.py`、Kilo の `.ts`、seed 3 本）。

## 完了記録

- 完了範囲: `build.py` が `generated/sourcemap.json` を書き、`--check` で比べる。テスト（実物の対応表が全行を重なりなく覆い、元の行と一致すること、一時パッケージでの書き出しとドリフト検出、整形後への写し方）。`generated/README.md` に形式、hooks の `AGENTS.md` に契約（`schemaVersion`）、`maintenance/docs/hook-distribution.md` の図に 1 行。
- 検証: `just --justfile agent-compat/hooks/agent-tooling/justfile test`（725 件成功、2 件スキップ）、`generate-check` 成功。
- 計画との差分: 区間の種類、整形後への写し方、パスの持ち方。[03-hook-source-map.md](../03-hook-source-map.md) の「実行中に判明した変更」と Step 4 の決定事項に反映済み。
