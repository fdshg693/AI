# このフォルダについて

`.cursor/rules/` は意図的に空にしている（Project Rules を配置していない。Git は空のフォルダを持たないので、clone 直後は存在しない）。

以前は各ディレクトリの `AGENTS.md` を 生成スクリプト（現在は [tools/coding-agent/agents-rules](../tools/coding-agent/agents-rules/README.md) の `--target cursor`）でコピーし、`.mdc` ファイルとして `.cursor/rules/` に生成していた。しかし Cursor はネストした `AGENTS.md` をネイティブに読み込み、親ディレクトリの内容と結合して（より具体的な方を優先して）適用する（詳細は [skills/plugins/ai-tools-knowledge/skills/cursor-memory/SKILL.md](../skills/plugins/ai-tools-knowledge/skills/cursor-memory/SKILL.md) 参照）。そのため生成した `.mdc` はリポジトリ各所の `AGENTS.md` と内容が重複するだけの二重管理になっており、削除した。

このリポジトリの `AGENTS.md` 群（ルート含む）をそのまま参照させれば Cursor 側の指示は足りる。

生成機能自体は `agents-rules -t cursor` として残しているが、`--target all` には含めておらず、このリポジトリでは実行しない。

**注意:** `.cursor/rules/` には `.mdc` も `.md` も置かないこと。`.md` の扱いは製品によって違う。

- Cursor の Agents Window: `.mdc` だけを rules として読み、`.md` は無視する。
- Grok Build の端末版 `grok`: `.cursor/rules/` 直下の `*.md` を、毎回のセッションで全文読む（[公式文書](https://docs.grok.com/build/features/project-rules)）。

この説明を `.cursor/rules/README.md` ではなくここに置いているのも、`grok` に毎回読ませないため。
