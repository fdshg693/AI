# Step2 実装メモ

> [../02-ruff-profile-and-runner.md](../02-ruff-profile-and-runner.md) の実行で決めたこと・分かったこと。後続ステップに要る事実は Step3・5 の本文に反映済み。

## 計画との差分

- **出力の分け方**: 計画では「結果を `temp/static-analysis/` に JSON で書く」だけだった。collector ごとに `collectors/<name>.json`（`CollectorResult`: name・error・duration_s・count・findings）を書き、対象の件数と解析したリポジトリ・未 checkout のリポジトリは `targets.json` に分けた。`--only ruff` のように一部だけ再実行しても、ほかの collector の結果が消えない。
- **除外**: 「判断」としていた `templates/` は、`templates/starter/` だけを除外した。starter は `templates/core/*/references/` を導入済みの形でコピーしたもの（`knowledge-vault` の `tools/vault/` は `schema.py` 以外同一）で、重複検出を埋める。`templates/core/` はテンプレートの本体なので残す。`plans/references/` に Python・TS は無い。
- **除外の書き方**: 接頭辞一覧ではなく fnmatch のパターン（`*` は `/` にも一致）にした。`plans/*/rough/*` を 1 行で書けるため。
- **PLR09xx の symbol**: ruff のメッセージに関数名が無い（`Too many branches (15 > 12)`）。指摘位置（`location`）が関数名の先頭を指すので、そのファイルの行・列から識別子を読んで `symbol` に入れた。C901 はメッセージから取る。
- **対象の列挙**: `repo_git.tracked_files`（各リポジトリで `git ls-files -z`）をそのまま使った。`git ls-files --recurse-submodules` を 1 回呼ぶ方法と結果は同じで、既存のヘルパーがフックの環境変数の扱いまで持っているため。未 checkout のサブモジュールは `.gitmodules` の宣言（`submodule_urls`）と checkout 済み（`submodule_paths`）の差で出す。

## 実測（2026-12-17、WSL2）

- 対象: Python 1,028・TS/JS 254 本、除外 52 本、10 リポジトリ（アンブレラ＋9 サブモジュール、未 checkout 0）。
- ruff: 799 件、0.3 秒（`just analyze` 全体で 0.5 秒）。内訳 complexity 565・bug-risk 89・simplification 83・performance 54・unused 6・lint 2。
- ルール別上位: C901 192、PLR0913 164、PLR0912 109、PERF401 54、PLR0915 51、PLR0911 49、B904 42、SIM105 33、B905 26。C901 は Step1 の見込み 198 から `templates/starter/` の分だけ減った。
- `ruff-analysis.toml` の `extend = "../../../pyproject.toml"` は設定ファイルからの相対で解かれ、ルートの `E4/E7/E9/F` も効いている（テスト `test_run_uses_analysis_profile` で確認）。

## 完了時の検証

- `uv run pytest tests/test_analysis_targets.py tests/test_analysis_ruff.py`（maintenance/scripts）: 9 passed。ruff の実物を呼ぶテストは 1 本（ruff は `dev` group にあるので CI でも動く）。
- `uv run ruff check`／`ruff format --check` と、解析用プロファイルでの自己検査: 指摘なし。
- `just analyze`、`just analyze --only ruff --out <dir>`、存在しない collector 名（argparse がエラー）を確認。
