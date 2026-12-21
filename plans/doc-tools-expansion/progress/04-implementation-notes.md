# Step 04 実装メモ

[../04-ja-proofreading.md](../04-ja-proofreading.md) の実行記録。2026-12-21、WSL2（Ubuntu 24.04）、pnpm 11.15.0、textlint 16.1.4、preset-ja-technical-writing 12.1.0、preset-ja-spacing 3.1.0（比較用）。使い捨てフォルダは `/tmp/ja-proofreading-textlint`。

## 実行方法

- `pnpm --dir <tl> add` はフォルダが無いと `ENOENT` で失敗する → 先に `mkdir -p`。
- `pnpm --dir <tl> exec textlint --config <絶対パス> <絶対パス>` で動く。カレントが `<tl>` になるので `--rules-base-directory` は不要。リポジトリの `pnpm-lock.yaml` は変わらない（`git status` で確認）。
- `--fix --dry-run --format diff` で差分のみ表示（半角カナ）。`--fix` は、ら抜き言葉が残ったままでも終了コード 0。

## 指摘量（`sentence-length`・`max-kanji-continuous-len` を外した設定）

| 文書                               | technical-writing    | ja-spacing を足すと |
| ---------------------------------- | -------------------- | ------------------- |
| `maintenance/docs/repo-layout.md`  | `no-doubled-joshi` 7 | +568                |
| `README.md`                        | 0                    | +349                |
| `maintenance/docs/device-setup.md` | `no-doubled-joshi` 1 | +82                 |

- `no-doubled-joshi` の 7 件は実際に読みにくい文だった → 残す。`max-ten` は 0 件 → 残す。
- ja-spacing は空白の文体の選択で誤りではない → 既定に入れない。

## 自分自身への適用

ja-proofreading の SKILL.md・README.md に当てたところ、「…規則:」のような箇条書きの前置きが `ja-no-mixed-period` で 3 件出た → `allowPeriodMarks: [":", "："]` を追加（プリセットの `periodMark: "。"` も書き直す）。残る `no-doubled-joshi` 2 件は「〜に〜に」を例として引用した箇所で、SKILL.md の「直さない」に当たる。

## 完了条件の確認

- SKILL.md のコマンドどおりに、同梱設定で半角カナ・ら抜き言葉の検出、`--fix` での自動修正を確認した。
