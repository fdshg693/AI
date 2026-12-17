---
type: Plan Step
status: planning-research
---

# Step 1: 現時点のコストパフォーマンス評価とコアごとの利用可能 ID の調査

> [00-overview.md](00-overview.md) の続き。コードは書かない。結果は Step2〜6 のプラン本文へ直接反映する。

## やること

`openrouter-models compare --json`（`tools/openrouter`）で現時点の intelligence × 価格の Pareto を取り、役割（simple / daily / complex / long-context）ごとの intelligence 下限と採用モデルを決める。あわせて、agentflow の各コアと、リポジトリ内でモデルを指定する各ツール（aim / aim2 / pwq / pwdo / GitHub Actions / issue-to-pr / claude-docker）で、そのモデルを実際にどの ID・エイリアスで指定できるか、課金形態は何かを調べる。

## 調査観点

### コスパ（openrouter-site と同じ手段）

- `openrouter-models compare --json` と `--price completion`・`--domains engineering` の出力。入力重視・出力重視の 2 軸で Pareto に載るモデルを一覧にする
  - 読む: `tools/openrouter/README.md` の compare 節、`tools/openrouter/src/core/{pricing,pareto,scope,bucket}.ts`（worst-case 単価・Pareto・既定の provider 範囲 `DEFAULT_PROVIDERS`・下限 `DEFAULT_MIN_INTELLIGENCE`）
- コーディングエージェント用途では入出力のどちらの単価が効くか（agentflow の実測 `usage` を `uv run agentflow runs show <run_id> --json` で見て、入力:出力トークン比を出す。キャッシュ読み取りの扱いも確認）
- 役割ごとの intelligence 下限の候補。simple（要約・定型）/ daily（通常のコード修正・todo_runner の worker）/ complex（plan・split・設計）/ long-context（1M 級）

### コアごとの指定方法・課金

- claude: エイリアス `haiku` / `sonnet` / `opus` / `fable`（＋`[1m]`）が現行のどの ID に解決されるか。claude-api スキルでモデル ID と価格を確認する（記憶で答えない）
- codex: 現行の Codex モデル ID と effort。`skills/plugins/ai-tools-knowledge/skills/codex-cli-use/SKILL.md`・`codex-sdk-use`
- copilot / copilot_cli: `copilot --model` で指定できる名前（`skills/plugins/ai-tools-knowledge/skills/copilot-cli-docs/output/topics/config.txt`）
- cursor: `skills/plugins/ai-tools-knowledge/skills/cursor-cli-use/memos/01-model-selection.md`
- cline: ClinePass で使える ID（`workflow/agentflow/AGENTS.md` の cline 節。2026-12-16 時点 `cline-pass/minimax-m3.1-flash`）
- agy: `gemini-4-*` のスラッグと effort（`workflow/agentflow/AGENTS.md` の agy 節）
- OpenRouter 経由のツール（aim2 / pwq / pwdo）: OpenRouter の ID をそのまま使えるか

### リポジトリ内の現状（軽い棚卸し）

- `git grep --recurse-submodules` で、`skills/**/output/**`・ロックファイル・`node_modules` を除いたモデル ID 風の文字列の出現箇所（プラン作成時点の粗い集計で、実設定は agentflow / aim / aim2 / pwq / pwdo の example、`.github/workflows/claude-issue-triage.yml` の `claude-sonnet-5`、GitHub Agentic Workflows、workflow 配下の example）。Step3 の正規表現と Step6 の対象一覧の素材にする

## 調査結果

（未実施。ここに「役割ごとの下限・採用モデル・コアごとの指定 ID・課金形態・参照 URL」を要約し、Step2 の `models.yaml` の初期値、Step4 の推奨構成、Step6 の対象一覧へ反映する）

## 進め方

- **実行主体**: Pareto の取得と採用判断はメイン。コアごとの指定 ID の確認（ドキュメント読み）は Explore サブエージェントにコアごとに並行で委任し、採否はメインが決める。
- **TODO化**: ステップ全体を 1 TODO。採用表をユーザーに一度見せて合意を取ってから完了にする（ここが以降すべての前提になるため）。
