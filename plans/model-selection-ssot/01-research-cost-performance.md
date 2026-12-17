---
type: Plan Step
status: implementing-done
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

- `git grep --recurse-submodules` で、`skills/**/output/**`・ロックファイル・`node_modules` を除いたモデル ID 風の文字列の出現箇所（プラン作成時点の粗い集計で、実設定は agentflow / aim / aim2 / pwq / pwdo の example、`.github/workflows/claude-issue-triage.yml` の `claude-sonnet-5`、GitHub Agentic Workflows、workflow 配下の example）。Step3 の正規表現と model-refs-replacement（当初は Step6）の対象一覧の素材にする

## 調査結果

2026-12-17 に実施。生データ・全候補・出典は [progress/01-research-results.md](progress/01-research-results.md)。採用表は 2026-12-17 にユーザーが確定した（Gemini 系の割り当てはユーザー指定で修正）。

- 物差し: 入力単価軸の Pareto を主にする。Claude Code の実測（直近 200 セッション）でキャッシュ読みを含めた入力側が費用の約 3/4 を占めたため。出力単価軸は同点に近いときの補助
- 役割の下限: simple ≥ 35、daily ≥ 45、complex ≥ 58。long-context は候補がほぼ全部 1M 級になったので独立の役割にしない（daily と同じ扱い）
- OpenRouter 上の採用: simple `deepseek/deepseek-v4.1-flash-1214`（41）、daily `moonshotai/kimi-k3.1-pro`（47）、complex `google/gemini-4-neon`（62）
- 退役候補: `gpt-5.6-luna`（`gpt-6-luna` に支配）、`claude-sonnet-5`・`claude-haiku-4.5`（同系の新世代が同額以下）、`google/gemini-2.5-flash`（OpenRouter から削除済み）

コアごとの採用（「未確認」は実機・実 API で ID を確かめていないもの。Step4・6 で確かめてから推奨にする）:

| コア／ツール                   | simple                              | daily                                 | complex                                                              | 課金                                                 | 確認                                                                                                         |
| ------------------------------ | ----------------------------------- | ------------------------------------- | -------------------------------------------------------------------- | ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| claude                         | `haiku`（→ `claude-haiku-5-5`、37） | `sonnet`（→ `claude-sonnet-5-5`、55） | `opus`（→ `claude-opus-5-5`、59）                                    | API 従量 or サブスク                                 | ID は claude-api スキル。エイリアスの解決先は Step4 のログで確認                                             |
| codex                          | （daily と同じ）                    | `gpt-6.1-terra`（51）                 | `gpt-6.2-sol`（57）。まれに `gpt-6.3-astra`（64、高額）              | ChatGPT サブスク                                     | 未確認（`codex debug models`）                                                                               |
| copilot / copilot_cli          | `claude-haiku-5.5`                  | `claude-sonnet-5.5`                   | `gemini-4-neon`                                                      | プレミアムリクエスト倍率                             | CLI の設定ドキュメントの列挙。実 API は未確認                                                                |
| cursor                         | `composer-2.5`                      | `composer-2.5` / `grok-4.7-medium`    | `claude-opus-5-5-high` / `gpt-6.2-sol-high`（または別の CLI を使う） | Cursor プラン（composer・grok は自社モデルの別料金） | スラッグは `agent --list-models` で確認（2026-12-17）。実行は未確認。Gemini 系は不具合報告があるので使わない |
| cline（ClinePass）             | `cline-pass/deepseek-v4.1-flash`    | `cline-pass/kimi-k3.1-pro`            | —                                                                    | ClinePass 定額                                       | ドキュメントのみ。実 API 確認済みは `minimax-m3.1-flash`（29、下限未満）だけ                                 |
| agy                            | `gemini-3.8-flash`（31）            | `gemini-4-hydrogen`（54）             | `gemini-4-neon`（62）                                                | Google ログイン                                      | hydrogen は確認済み、3.8-flash・neon は未確認                                                                |
| OpenRouter（aim / pwq / pwdo） | `deepseek/deepseek-v4.1-flash-1214` | `moonshotai/kimi-k3.1-pro`            | `google/gemini-4-neon`                                               | 従量                                                 | カタログに存在。pwq / pwdo の画像入力は model-refs-replacement                                               |
| API 直（GitHub Actions 等）    | `claude-haiku-5-5`                  | `claude-sonnet-5-5`                   | `claude-opus-5-5`                                                    | 従量                                                 | claude-api スキル                                                                                            |

agentflow の既定・ドッグフードの推奨（Step4 へ反映）: `models.default` を `haiku` から `sonnet`（daily）に上げる。既定は worker がコード修正に使うため daily の下限を満たすものにする。ドッグフードは plan / split に `sonnet`、execute はタスクの `model`（`allowed_models = ["haiku", "sonnet", "opus"]`）。

## 実行中に判明した変更

- Gemini 系（agy・Google のモデルを選ぶ場面）はユーザー指定で simple `gemini-3.8-flash`・daily `gemini-4-hydrogen`・complex `gemini-4-neon` に固定する。`gemini-3.8-flash`（31）は simple の下限 35 未満だが、Gemini 系の最安として下限の例外にする（Step2 の SSOT に例外として理由付きで書く）
- Codex の complex はユーザー指定で `gpt-6.2-sol`（57、complex の下限 58 未満の例外）を基本にし、`gpt-6.3-astra`（64）はまれに使う高額枠にする。astra は単価が sol の 4 倍のため
- Cursor はユーザー指定で特殊扱いにする。軽量・基本は自社モデルの別料金枠（`composer-2.5`・`grok-4.7-*`）、精度が要るときだけ Claude / GPT のハイエンド（`claude-opus-5-5-high`・`gpt-6.2-sol-high`）か、そもそも別の CLI を使う。Cursor の Gemini 系は不具合が報告されているので採用しない。composer・grok は OpenRouter の物差しの外なので、役割の下限は Cursor には当てはめない
- long-context の役割を独立させない（上記）。Step2 の `roles` は simple / daily / complex の 3 つにする
- agentflow の実行記録が手元に無く、入出力比は Claude Code のセッションログで代用した

## 進め方

- **実行主体**: Pareto の取得と採用判断はメイン。コアごとの指定 ID の確認（ドキュメント読み）は Explore サブエージェントにコアごとに並行で委任し、採否はメインが決める。
- **TODO化**: ステップ全体を 1 TODO。採用表をユーザーに一度見せて合意を取ってから完了にする（ここが以降すべての前提になるため）。
