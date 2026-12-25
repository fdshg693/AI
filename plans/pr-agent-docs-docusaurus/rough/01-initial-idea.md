---
type: Rough Plan
status: drafting
---

# pr-agent-docs を上流の Docusaurus 移行に追従させる ラフプラン

## 何がしたいか（ざっくり）

`skills/plugins/cicd/skills/pr-agent-docs/download_pr_agent_docs.py` が、上流のドキュメントを取得できなくなった。新しい構成から取れるように直す。

## 何が起きているか

2026-12-25 に確認した。

- 最初に取る `docs/docs/summary.md`（目次）が 404 になり、ダウンロード全体が失敗する。
- 上流 `The-PR-Agent/pr-agent` が 2026-09-27 の `9f8f6fb1`（#3713）で MkDocs から Docusaurus に移行し、目次ファイルが無くなったため。
- 同梱の `output/` は古い構成のまま残っていて、読むことはできる。起動時の失敗は、案内を出して先へ進む。
- 起動方法（`uv run` + PEP 723）は対応済みで、この件とは関係ない。

## 上流の新しい構成

- `docs/docs/` に `.md` と `.mdx` が合わせて 43 件。`index.mdx` と `commands/improve.mdx` だけが `.mdx`。
- `tools/` が `commands/` に変わった。`core-abilities/`・`faq/`・`installation/`・`overview/`・`usage-guide/` は同じ名前で残っている。
- 並びと見出しは `docs/sidebars.js` にある。

## 気になっている点・迷っている点

- **ページ一覧の取り方**: `gh api` の git trees で `docs/docs/` 以下の `.md`・`.mdx` を列挙するのが簡単そう。`sidebars.js` は JavaScript なので解析が壊れやすい。ただし、目次に載っていないページは取らないという今の方針は保てなくなる。
- **索引**: `SKILL.md` は `output/summary.md` を索引として読ませている。各ページのタイトルと説明から自前で作る？ `codegraph-docs` の `download_codegraph_docs.py` が同じことをしているので、書き方を参考にできる。
- **`.mdx`**: import や JSX が混ざる。2 件だけなので、そのまま保存しても読めるかを先に見る。拡張子を `.md` に揃えるかも決める。
- **消えたページ**: `output/tools/` などの古いコピーを残すと、古い内容で答えてしまう。`_meta.json` の `files` に載っていた分だけを消すのが安全そう。
- **途中で失敗したとき**: 一部だけ新しい状態にならないように、全件取れてから入れ替える？

## 次にやること

1. `index.mdx` と `commands/improve.mdx` の中身、各ページの frontmatter（タイトル・説明の有無）を確かめる。
2. ページ一覧の取り方と索引の作り方を決める。
3. [plan-writing.md](../../guides/plan-writing.md) のフォーマットで詳細プランにする（単一ファイルで済みそう）。`SKILL.md` の「スナップショットの範囲」の説明と `meta.version` の更新、別フォルダへ配置しての `--force` の動作確認も含める。
