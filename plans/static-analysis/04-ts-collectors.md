---
type: Plan Step
status: implementing-done
---

# Step 4: TS/JS の collector

> [00-overview.md](00-overview.md) の続き。採用ツールは [01-research-tools.md](01-research-tools.md) で確定済み。

## やること

knip で TS/JS の未使用ファイル・export・依存を出す collector を足す。複雑度（lizard）と重複（jscpd）は Step3 の collector が TS/JS も扱うので、ここでは扱わない。

対象範囲（Step1 で確定）:

- pnpm workspace のメンバー（12 個）: ルートから knip のワークスペースモードで 1 回
- workspace 外で `package.json` を持つパッケージ（`mcps/dynamic_prompt/admin-web` など）: `-D <dir>` で個別に
- パッケージに属さない TS/JS（`skills/plugins/*/skills/*` のスクリプト、`agent-tooling` の `adapters/kilo`、`.claude/workflows`）: entry を定義できないので knip の対象外（複雑度・重複は Step3 で見る）

## 読むべきファイル・実行推奨Grep

**対象パッケージと依存の入れ方を確かめるため（優先度: 高）**

- 読む: `pnpm-workspace.yaml`、root `package.json` — workspace に入っているパッケージと入っていないパッケージ
- 読む: 各パッケージの `package.json`・`tsconfig.json`（tsconfig あり: `site/skills-site`、`site/openrouter-site`、`site/openrouter-site/refresher`、`tools/llm/aim2`、`tools/openrouter`、`tools/browser/pwdo`、`tools/browser/pwq`、`mcps/dynamic_prompt/admin-web`。tsconfig なし: `tools/linear-cli`、`workflow/agentflow/src/agentflow/cores/cline/bridge`、`workflow/playwright-app`、`site/skills-site/api`、`site/tools-site`）
- 読む: `maintenance/docs/justfile-conventions.md` — Windows と WSL で同じ意味になるレシピの書き方

## 触るファイル

- 新規: `maintenance/scripts/analysis/collectors/knip.py` — `pnpm exec knip -c <絶対パス> --no-progress --no-exit-code --reporter json`
- 新規: `maintenance/scripts/analysis/ts-config/knip.json` — パッケージ外に置く設定（`-c` に絶対パスで渡す。ワークスペースモード用）
- 新規: `maintenance/scripts/analysis/ts-config/knip-package.json` — workspace 外のパッケージを `-D` で解析するときの設定（`ignore` だけ）
- 変更: `maintenance/scripts/analysis/collectors/__init__.py`（`knip` を登録）、`maintenance/scripts/AGENTS.md`（`analysis/` の説明に knip）
- 新規: `maintenance/scripts/tests/test_analysis_collectors_knip.py`
- 変更: root `package.json`・`pnpm-lock.yaml` — `knip` を devDependencies に版固定で追加

## 決定事項・注意点／落とし穴

- パッケージの中に設定ファイルを置かずに済む方法を優先する（Step3 と同じ理由）。どうしても要る場合は、そのサブモジュールでコミットしてからアンブレラでポインタを更新する 2 段階になることを前提にする
- `node_modules` が入っていないパッケージでは依存解決が効かず誤検知が増える（Step1 では admin-web で `next` の binaries 1 件だけ）。未インストールのパッケージは飛ばして「解析しなかった」と出すか、事前に `pnpm install` を促す
- knip の設定の初期値（Step1 で files 88 → 0、exports 33・types 11・devDeps 2 まで減った）: `ignore: ["**/generated/**"]`、ルート `"."` の `entry`・`project` を空、ルートの devDependencies（commitlint・secretlint・ccusage など）を `ignoreDependencies`、`site/skills-site` の entry に `scripts/*.{mjs,cjs}`・`tests/**/*.test.mjs`、`site/skills-site/api` の entry に `src/functions/*.js`
- knip にはファイル一覧を渡せない（entry/project の glob）。`.gitignore` と node_modules は自分で外す。Junction の扱いは未確認なので、ワークスペースのメンバーに Junction が無いことを前提にし、変わったら見直す
- `.astro` は knip の astro プラグインが自動で有効になる。`.vue` は今は無い
- aim2 の `providers/*` の default export は動的に読まれている可能性があり、指摘をそのまま信じない（レポートで「要確認」）
- Windows の PowerShell で `pnpm exec` が通ることを確認する（`powershell.exe` は `&&` を解釈しない）
- `agent-tooling` の `hooks/generated/kilo/*.ts` は `adapters/kilo` の複製なので、Step2 の除外一覧で外す
- テストは Step3 と同じく、ツールの出力をフィクスチャで与える（CI は Node 製の解析ツールを前提にしない）

## ルール更新ポイント

- なし（Step6 にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) 依存の追加と 1 パッケージでの試行、(2) 全パッケージへの適用と collector 化、の 2 項目。

## 実行中に判明した変更

- 2026-12-17（Step1）: 採用ツールを knip に確定。複雑度と重複は Step3 へ移したので、このステップは knip の collector だけになった。対象範囲と knip の設定の初期値を書いた。
- 2026-12-17（Step4 完了）: knip は 6.56.0 に固定した（6.56.2 は公開から 1 日未満で、pnpm が `pnpm-workspace.yaml` に `minimumReleaseAgeExclude` を書き込むため）。workspace 外のパッケージ用に設定を 2 つに分けた。未インストールのパッケージは解析したうえで依存系の指摘だけ落とす。詳細は [progress/04-implementation-notes.md](progress/04-implementation-notes.md)。
