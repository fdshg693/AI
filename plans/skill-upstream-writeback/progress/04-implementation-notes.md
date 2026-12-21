# Step 4 実装メモ

## ハンクの対応

- `difflib.SequenceMatcher` は隣り合う変更行を 1 つの `replace` にまとめる。配布ファイルでは、別のソースから来た 2 行が隣り合う（例: inlined の末尾と、ビルダーが書いた区切り行）ので、両方を直すと 1 ハンクが区間をまたぎ、対応不可になった。出入りの行数が同じ置き換えは 1 行ずつ対になるので、区間の境目で切ってから対応させる（`_split_at_segments`）。行数の違うハンクは切り方が決まらないので対応不可のまま。
- 挿入は、前の行が元の行を持つ区間ならその行の後、そうでなければ次の行の前に入れる。どちらもビルダーの行なら対応不可。
- 当てる位置は「区間の元の行番号」から ±5 行で、置き換える行（挿入なら隣の行）が一致する所を探す。最後の判定は再ビルドの一致なので、ずれた所に当たっても書き戻しは成立しない。
- 2 つのエージェントのコピー（claude・codex）が同じ scenario の同じ行を同じに直したときは、同じ編集として 1 回だけ当てる。違う直し方なら止まる。

## ロックとビルド

- 計画から manifest の記録まで、プロジェクトのロックを 1 回取ったまま行う（ビルドもロックの中）。ストアのロックが無いので、`skills upstream` のような 2 段階にする理由が無い。
- ビルドの前に `git status --porcelain` で `generated/` の未コミットの変更を調べる。git が無い・リポジトリでないときは調べられないので止めない。
- 失敗時は `_Undo` で元のソースを戻し、もう一度 `build` を実行する。その再ビルドも失敗したら、エラーに「`build` を手で実行する」と足す。
- `command_available` はビルドコマンドの先頭の語だけを PATH で探す（`just` が無い Windows 向け）。

## 実データでの確認

- `/Users/seiwan/C/AI` を local source にした一時プロジェクトへ `nested_agents_md`（claude・codex）を入れ、`find_repo_root` に 1 行足して `--dry-run` と `--patch` を実行した。`agent-compat/hooks/agent-tooling/agent_tooling/core/discovery.py` の 8 行目の後への挿入に対応し、アンブレラで `git apply --check` が通った。実際のソースへの書き込みと `just ... generate` は、同時作業中のリポジトリを書き換えるので実行していない（書き込み・再ビルド・巻き戻しはテストの一時 source で確かめた）。

## 完了記録

- 完了範囲: `hooks upstream`（3 者比較、sourcemap での対応、再ビルドと一致確認、`check`、巻き戻しと再ビルド、manifest の付け直し、登録エントリの skip、`distributable: false` の skip、別 source・GitHub source の終了コード 3、`generated/` の未コミット・ツール不在の終了コード 4）と `--patch`。版 0.27.0 と CHANGELOG、`docs/hooks.md`、README の表、`docs/cli-reference.md` の再生成。
- 検証: `uv run pytest tools/skill-tools/tests`（907 件成功、4 件スキップ。新規 `test_hooks_upstream.py` 15 件）、`uv run ruff check tools/skill-tools`、上記の実データでの `--dry-run`・`--patch`。
- 計画との差分: コマンド本体のモジュールを分けたこと、区間をまたぐ置き換えの分割。[04-hooks-upstream.md](../04-hooks-upstream.md) の「実行中に判明した変更」に反映済み。
