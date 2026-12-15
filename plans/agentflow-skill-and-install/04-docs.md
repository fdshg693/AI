---
type: Plan Step
status: implementing-done
---

# Step 4: 置き場所の基準と導入手順の文書

## やること

「`workflow/` は登録せず、付属スキルも持たない」という記述を新しい基準に直し、`agentflow` のインストール手順を利用者向け文書に足す。

## 読むべきファイル・実行推奨Grep

**古い前提の記述を漏れなく見つけるため（優先度: 高）**

- Grep: `agent-compat-tools`・`agent-compat/_plugin` を、アンブレラと `workflow/` の `*.md` で — 付属スキルの置き場所を列挙している箇所
- Grep: `repo-tools.yaml` と `workflow` が同じ行に出る箇所 — 「載せない」と書いた箇所
- Grep: `tools/_plugin`・「`tools/` の CLI」「`tools/` 配下」を `maintenance/`・`docs/`・`README_EN.md` で — `agent-compat` を含まない行の列挙漏れ
- 読む: `maintenance/docs/repo-layout.md` の「置き場所の判定基準」と「コミットは 2 段階」

**導入手順の形を揃えるため（優先度: 中）**

- 読む: `docs/integrations/cli-tools.md`・`docs/integrations/justfile` — `*-local` レシピの形

## 触るファイル

### 変更（`workflow/`）

- `README.md` — 冒頭の方針（既定は登録しない。登録するのは他のリポジトリから使うインストール型の CLI だけ）と、`_plugin/workflow-tools` への案内
- `agentflow/AGENTS.md` — 「他のリポジトリで使う」に `skill-tools install-tools agentflow` と、extra を足して入れ直す手順

### 変更（アンブレラ）

- `maintenance/docs/repo-layout.md` — 判定基準の表、サブモジュールの表、集約生成が見るサブモジュールの列挙
- `maintenance/docs/tool-companion-skills.md`・`repo-tools-config.md`・`skill-risk-maintenance.md`・`lefthook-automation.md` — 対象パスの列挙に `workflow/` を足す
- `maintenance/docs/tools-directory-layout.md`・`tool-conventions.md` — `tools/` だけを前提にした対象範囲と版数の場所
- `maintenance/plugin/skills/` の `exploring-this-repo`・`skill-dogfooding`・`changing-skills-and-tools`・`discovering-skills` の各 `SKILL.md` — 同上
- `README.md`（サブモジュール節の `workflow/`。ツール節は生成物なので触らない）・`README_EN.md` — 「`repo-tools.yaml` には載せない」を直す。`README_EN.md` は手書きのプラグイン置き場の列挙にも足す
- `docs/integrations/cli-tools.md`・`justfile` — `agentflow` の節と `agentflow-local` レシピ
- `docs/integrations/claude-code.md` — 前提ツールの補足に `workflow-tools` を足す
- 生成: `maintenance/docs/index.md`、`uv.lock`（`agentflow/AGENTS.md` の変更で版数が上がるため。入れ忘れると CI の `uv lock --check` が落ちる）

## 決定事項・注意点／落とし穴

| 決定                                                            | 理由                                                                                                    |
| --------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------- |
| `agentflow-git` レシピは作らない                                | 非 editable では cline コアの bridge と見本ファイルが入らず、`--version` が読む `pyproject.toml` も無い |
| 基準の全文は `repo-layout.md` に書き、ほかは 1 行とリンクにする | 判定基準の正本が repo-layout のため                                                                     |

- `install-tools agentflow` をもう一度実行すると、extra が `[claude]` だけの状態に戻る。codex などを足した人向けに、その旨と入れ直しのコマンドを書く。
- `maintenance/plugin` の SKILL.md を変えたら `meta.version` を上げる。

## ルール更新ポイント

このステップ自体が対象（上の「触るファイル」）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 1 項目（コミットは `workflow/` → アンブレラの 2 つ）。
- **検証**: 上の Grep をもう一度実行して古い記述が残っていないこと、`textgraph` でリンク切れが増えていないこと、`uv run --directory maintenance/scripts python -m precommit fix --all` で差分が出ないことを確かめる。

## 実行中に判明した変更

- `skill-tool-relations.md` と `committing/SKILL.md` も同じ前提で書かれていたので直した。詳細と完了記録は [progress/04-completion.md](progress/04-completion.md)。
