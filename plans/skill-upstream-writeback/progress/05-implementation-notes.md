# Step 5 実装メモ

## 実装メモ

- `editable` は `RepoTool.editable` プロパティで、install コマンドを `shlex.split` した語に `--editable` があるかで判定する（引用符の解釈に失敗したら文字列の包含で判定）。
- `tools reinstall` は名前が必須（`nargs="+"`）。名前なしは argparse の使い方エラーで終了コード 2。全部が editable で飛ばされたときは何も実行せず 0。
- `--dry-run` は計画に無かったが、`tools install` と揃えるために足した。
- コミット先の案内は、ツールのパスで `git rev-parse --show-toplevel` を取り、そのルートで `git status --short -- <ルートからの相対パス>` を出す。ツールのディレクトリで実行すると `?? ./` のように cwd 相対になり、どのファイルか分からないため。

## 実データでの確認

- アンブレラを source に `tools reinstall aim2 skill-tools --dry-run`: `skill-tools` は skip、`aim2`（`pnpm add -g .`）は `would reinstall`。
- `tools list --json` で `editable: true` は 19 件（計画の想定どおり）。

## 完了記録

- 完了範囲: `tools list --json` の `editable`、`tools reinstall`（名前必須・editable の skip・`--force`・`--dry-run`・git リポジトリと状態の表示）。版 0.28.0 と CHANGELOG、`docs/cli-reference.md` の再生成。
- 検証: `uv run pytest tools/skill-tools/tests`（919 件成功、4 件スキップ）、`ruff check`・`ruff format --check`、上記の実データでの確認。
- 計画との差分: `--dry-run` の追加と、git status の実行位置。[05-tools-direct-edit.md](../05-tools-direct-edit.md) の「実行中に判明した変更」に反映済み。
