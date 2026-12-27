---
type: Rough Plan
status: drafting
---

# AI チャットアプリの機能をスキルにする（ラフ）

急がない。思いついたものを積む場所で、当面は[チャット用スキル](../../chat-skills-environments/00-overview.md)を優先する。`chat-skills/` ができたら、そちらの `plans/` へ移す。

## 何がしたいか（ざっくり）

「チャットの中で動くスキル」とは別に、チャットアプリの機能そのもの（何ができて、いつ使うと良いか）を知識スキルにする。対象は Claude・Gemini・ChatGPT だけ。

今ある `ai-chat-apps` は「機能名から公式ページを引く」索引。ここで足したいのは、使い分けや実際に使って分かったことまで踏み込むもの。

## 候補

- **Claude**
  - ブラウザ版の Claude Code（claude.ai/code）: 手元の Claude Code との違い、リポジトリや環境の渡し方、向く作業
  - Artifacts: 何者か。ページ・Docs・Slides などの種類、公開範囲、データの保存、Claude Code からの作成
  - Projects の旧版と新版（beta）、Cowork と chat の境目
- **ChatGPT**
  - Plugins と Skills の関係、GPTs の廃止後の移し先
  - ChatGPT Work、Space、Sites
- **Gemini**
  - Gems から Skills への移行後の姿、Canvas、Notebooks

## 迷っている点

- `ai-chat-apps` に節を足すのか、機能ごとに別のスキルにするのか。索引は軽いままにしたいので、踏み込む機能だけ分ける案が有力。
- ブラウザ版の Claude Code は `cc-knowledge` の `claude-code-docs` と重なる。どちらに置くか。
- 機能の改名・廃止が月単位で起きる。どこまで書くと保守が割に合わなくなるか。

## 詳細プランに進める目安

- 環境の検証（`environments/`）が 3 アプリぶん終わっている。
- 同じ機能について 2 回以上調べ直した、または使い方で失敗した。そういう機能から 1 つずつ始める。
