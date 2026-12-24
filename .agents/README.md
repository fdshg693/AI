# .agents フォルダ使い方

`.agents` フォルダは Codex にも Antigravity にも使われるため、使い分けが必要

- Codex は `.agents\plugins\marketplace.json` のマーケットプレイスから、`skills/plugins/ai-tools-knowledge`（`.codex-plugin/plugin.json` を同梱）を読み込む
- Antigravity は `.agents\plugins` でなく `_agents\plugins` にプラグインを配置
- `.agents\rules\*.md` は Antigravity のワークスペース Rules。リポジトリ各所の `AGENTS.md` から
  [tools/coding-agent/agents-rules](../tools/coding-agent/agents-rules/README.md) CLI（`agents-rules -t antigravity`）で生成する。
  lefthookでは自動実行しないため、必要なときに手動で再生成する。手編集しない。ルート直下のAGENTS.mdは
  `trigger: always_on`、それ以外は対象ディレクトリにスコープした`trigger: glob`で生成される。
  frontmatterキー名（`trigger`・`description`・`globs`）の根拠は公式ドキュメント
  [docs/rules](https://antigravity.google/docs/rules) で、要約は
  [skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md](../skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md)
  を参照。生成する `glob:` は公式が受け付ける単数形（正式名は `globs:`）。
