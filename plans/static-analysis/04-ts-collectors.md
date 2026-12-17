---
type: Plan Step
status: planning-research
---

# Step 4: TS/JS の collector

> [00-overview.md](00-overview.md) の続き。採用ツールは [01-research-tools.md](01-research-tools.md) の結果で確定させる（下は仮置き）。

## やること

Step1 で決めた範囲（pnpm workspace のメンバーと、それ以外の扱い）の TS/JS に対して、未使用ファイル・export・依存と、複雑度の指摘を出す collector を足す。重複は Step1 で `jscpd` を採った場合は Step3 の重複 collector に TS も含め、ここでは扱わない。

## 読むべきファイル・実行推奨Grep

**対象パッケージと依存の入れ方を確かめるため（優先度: 高）**

- 読む: `pnpm-workspace.yaml`、root `package.json` — workspace に入っているパッケージと入っていないパッケージ
- 読む: 各パッケージの `package.json`・`tsconfig.json`（tsconfig あり: `site/skills-site`、`site/openrouter-site`、`site/openrouter-site/refresher`、`tools/llm/aim2`、`tools/openrouter`、`tools/browser/pwdo`、`tools/browser/pwq`、`mcps/dynamic_prompt/admin-web`。tsconfig なし: `tools/linear-cli`、`workflow/agentflow/src/agentflow/cores/cline/bridge`、`workflow/playwright-app`、`site/skills-site/api`、`site/tools-site`）
- 読む: `maintenance/docs/justfile-conventions.md` — Windows と WSL で同じ意味になるレシピの書き方

## 触るファイル

- 新規: `maintenance/scripts/analysis/collectors/typescript.py`（ツール名は Step1 で確定）
- 新規: `maintenance/scripts/analysis/ts-config/`（パッケージ外から渡す設定。採用ツールが必要とする場合）
- 新規: `maintenance/scripts/tests/test_analysis_collectors_typescript.py`
- 変更: root `package.json`・`pnpm-lock.yaml` — 採用ツールを devDependencies に入れる場合

## 決定事項・注意点／落とし穴

- パッケージの中に設定ファイルを置かずに済む方法を優先する（Step3 と同じ理由）。どうしても要る場合は、そのサブモジュールでコミットしてからアンブレラでポインタを更新する 2 段階になることを前提にする
- `node_modules` が入っていないパッケージでは依存解決が効かず誤検知が増える。未インストールのパッケージは飛ばして「解析しなかった」と出すか、事前に `pnpm install` を促す
- Astro（`.astro`）・Vue など TS 以外のファイルを含むパッケージでの対応状況は Step1 の結果に従う
- Windows の PowerShell で `pnpm exec` が通ることを確認する（`powershell.exe` は `&&` を解釈しない）
- `agent-tooling` の `hooks/generated/kilo/*.ts` は `adapters/kilo` の複製なので、Step2 の除外一覧で外す
- テストは Step3 と同じく、ツールの出力をフィクスチャで与える（CI は Node 製の解析ツールを前提にしない）

## ルール更新ポイント

- なし（Step6 にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) 依存の追加と 1 パッケージでの試行、(2) 全パッケージへの適用と collector 化、の 2 項目。
