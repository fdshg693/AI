---
type: Plan Step
---

# Step 1: 索引を無くす

## やること

`check`・`fix`・`impact` を、索引なしで毎回メモリ上に読み込んで動くようにする。`check` の出力を、クリックで開ける `path:line` 形式にする。

## 読むべきファイル・実行推奨Grep

**置き換える範囲を確認するため（優先度: 高）**

- 読む: `tools/textgraph/textgraph/check.py` の `find_broken_links`・`_finding_for_edge`・`_suggest` — `StoredEdge` と「索引に残った古い解決先」（`edge.resolved`）に頼っている箇所
- 読む: `tools/textgraph/textgraph/cli.py`、`query.py`、`scan.py` — stale 判定と `GraphStore` の利用箇所
- Grep: `store|GraphStore|is_index_stale`（`tools/textgraph/`）

**残す挙動を確認するため（優先度: 中）**

- 読む: `tools/textgraph/tests/test_check.py`・`test_query.py` — 解決・候補の期待値は変えない
- 読む: `maintenance/docs/tool-conventions.md` — `--version` と設定の規約

## 触るファイル

- 新規: `textgraph/snapshot.py` — ある時点のファイル一覧と本文を返す読み取り口。この Step では作業ツリーだけを実装する
- 新規: `textgraph/fix.py` — `check.py` から書き換え処理を移す（`check.py` は 685 行あり、Step 2・3 でさらに増える）
- 変更: `textgraph/check.py`、`query.py`、`scan.py`、`cli.py`、`config.py`、`config.example.toml`
- 削除: `textgraph/store.py`
- 変更: `tests/`、`README.md`、`pyproject.toml`、`tools/_plugin/my-tools/skills/textgraph/` の `SKILL.md`・`README.md`

## 決定事項・注意点／落とし穴

- **出力**: 1 件 1 行で `path:line: リンク -> 理由（候補があれば候補）`。最後に件数を 1 行出す。`--json` は今の形（`findings` と `external`）を保つ。
- **位置引数 `check [PATH...]`** はリンク元の絞り込み。ファイルもフォルダも取り、cwd からの相対で解決する。リンク先の解決には常に全ファイルを使う。
- **`impact` の対象を文書以外にも広げる**。コードや設定ファイルを指す文書も調べられるようにする。今は索引にある文書しか指定できない。
- **`ignore_targets`** を `.textgraph.toml` に足す。書かれたリンク先に glob を当て、一致したリンクを検査しない。`exclude` はファイルごと外すので、雛形の 1 リンクのために残りのリンクまで見なくなる。
- **索引に残った古い解決先は使えなくなる**。ファイル名だけのリンクなど、一部の rename 候補が出なくなる。Step 3 の `fix` が差分から正確に求めるので、ここでは補わない。該当するテストは、消す理由を書いて消す。
- **廃止したコマンド**（`init`・`sync`・`status`・`files`・`--baseline`）は互換用に残さない。`--baseline` は代わりができる Step 2 で消す。
- **作業ツリーに無い追跡ファイル**（`rm` しただけ）は、ファイル一覧から外す。`git ls-files --cached` には残るので、そのまま読むと落ちる。リンク先としても「無い」と数える。
- **gitignore 対象を指すリンクは、ディスクに無くても `external` に数える**（`git check-ignore`）。今はディスクにあるときだけ `external` で、新しい clone や CI では切れになる。`temp/` のようなフォルダ用のパターンは、実在しないパスでは末尾の `/` を付けて問い合わせないと一致しない。問い合わせは、見つからなかったリンクだけをまとめて 1 回で行う。
- **サブモジュールを単体で clone した場合**、`../` でルートの外へ出るリンクは確かめられない。親リポジトリが無いとき（`git rev-parse --show-superproject-working-tree` が空）は切れにせず `external` に数える。親があるときは今までどおりディスクを見て、無ければ切れにする。
- `.gitignore` の `.textgraph/` は残す。消すと、各端末に残った索引が未追跡として現れる。
- 版はこの Step で手で 0.3.0 に上げる。自動の patch バンプは、手で上げてステージしたコミットには重ならない。後の Step のコミットでは自動の patch バンプに任せる。

## ルール更新ポイント

- `README.md` とスキルの `init`/`sync` に関する記述を、同じコミットで直す（全面的な書き直しは Step 4）。途中で止めても、動かない手順が残らないようにする。

## 作業単位

- [x] `fix.py` を切り出す（挙動は変えない）
- [x] 索引なしの `check`・`fix`・`impact` に切り替え、`store.py` と 4 コマンドを消す。README・スキルの該当箇所と版も直す
- [x] `check` の出力形式と `PATH...`、`impact` の対象拡大
- [x] `ignore_targets`

## 実行中に判明した変更

- clone との差は `README.md`・`README_EN.md` の `.cline/` だけだった。`workflow` の `_umbrella/` は `.gitignore` にあるので、gitignore の判定で `external` になる。Step 5 の `ignore_targets` と `workflow/.textgraph.toml` を外した。
- `git check-ignore` に末尾 `/` 付きで問い合わせると、CRLF の `.gitignore` の空行や `*` にも一致し、本物の切れが隠れた。一致したパターンも見て、末尾が `/` の規則だけを採る。サブモジュールの中のパスが混ざると一括の問い合わせ全体が失敗するので、分割してやり直す。
- リポジトリの外で実行したときの終了コードは、`check` でも 1（切れあり）だった。すべてのコマンドで 2 にした。

## 進め方

- **実行主体**: メインエージェント。検証は `uv run --directory tools/textgraph pytest` と、全リポジトリでの `check`。切れは 7 件（`templates` 4、`experiments` 3）で、どのリポジトリも 2 秒以内に終わることを確かめる。加えて、作業用フォルダに `--recurse-submodules` で clone した状態でも `check` し、手元との差が `README.md`・`README_EN.md` の `.cline/` と、`workflow` の `_umbrella/` だけになることを確かめる（この 2 種は Step 5 で `ignore_targets` に入れる）。件数が違えば、その間のコミットによるものかを見る。
