# Step 2 実装メモ

## ロックの分け方

- `store.py` の不変条件は「ストアとプロジェクトのロックを同時に持たない」。Step 1 は計画から書き込みまでを 1 回のプロジェクトロックで行っていたが、link の entry はストアのロックの中で計画・記録しなければならないので、1 回のロックにまとめられない。
- そこで 2 段階にした。(1) プロジェクトのロックで対象を選び、コピーの entry を計画する。ストアごとにロックを取り、link の entry（ストアの manifest の entry）を計画する。衝突が 1 つでもあれば何も書かずに止まる。(2) 書くときは、コピーの entry はプロジェクトのロック、ストアはストアごとのロックを取り直し、計画し直す。(1) と同じ計画（ファイル・動作・L と S のハッシュ）のときだけ書き、違えば止まる。
- 書き込みはグループ（コピーの entry・ストアごと）単位で、グループごとに source の退避と復元が効く。後のグループが失敗しても、前のグループで書いた分は残る。1 つのプロジェクトでコピーと link が混ざるのはまれなので、ここまでで足りるとした（ヘルプに明記）。
- 同じストアの entry を複数の配置先（`.claude/skills` と `.agents/skills` など）がリンクしている場合は、ストアのパスで重複を除いて 1 回だけ計画する。

## ストアの記録の付け直し

- `Store.locked_manifest()`（ロックを取り journal を回復してストアの manifest を返す）と `Store.record_files_locked()`（entry の `files` だけを書き換える）を足した。`apply_upstream` の `record` コールバックで呼ぶので、付け直しに失敗すると source は退避から戻る（`test_failed_store_record_restores_the_source`）。
- `_print_plans` の `unchanged` 行は、ストアのコピーをプロジェクト相対で出せないので `store <path>` と出す。

## `--patch`

- 元の中身は `base unavailable` を避けるため、記録したハッシュと一致するときだけ使う。local は clone のファイル、GitHub は `GitHubSource(owner, repository, <記録した commit>)`（commit SHA をそのまま ref にできる）。
- 差分は `diff --git` の見出しを付け、新規・削除には `new file mode`／`deleted file mode` を付ける（実行権限は配置先・source のファイルから取る）。`difflib.unified_diff` は末尾改行の無い行に印を付けないので、`\ No newline at end of file` を自分で足す。`git apply --check` と実際の `git apply` をテストで確かめた（変更・新規・削除）。
- `--patch` は引数を省ける（`nargs="?"`）ので、`--patch alpha` だと `alpha` がファイル名になる。例は `upstream alpha --patch` の順にし、ヘルプにも書いた。
- 新しいファイルの `.gitignore` 判定は local の clone があるときだけ。GitHub の entry では判定しない（バンドルポリシーの除外だけが効く）。

## 完了記録

- 完了範囲: link 方式の entry の書き戻し（ストアの記録の付け直し、終了コード 4 での復元）と `--patch`（標準出力・ファイル、GitHub・別の clone・link の entry、`base unavailable`・`binary` の除外、`--force` の拒否）。版 0.25.0・0.26.0 と CHANGELOG、`docs/link-mode-and-store.md` の編集時の案内、`docs/cli-reference.md` の再生成。
- 検証: `uv run pytest tools/skill-tools/tests`（892 件成功、4 件スキップ。`test_upstream.py` は 35 件）、`uv run ruff check tools/skill-tools`。
- 計画との差分: ロックの 2 段階化、GitHub entry の commit 欠落は起こらないこと、`--patch` が設定中の source を使わないこと。いずれも [02-link-and-patch.md](../02-link-and-patch.md) の「実行中に判明した変更」に反映済み。
