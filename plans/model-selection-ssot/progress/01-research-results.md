# Step1 調査: 詳細結果メモ

> [../01-research-cost-performance.md](../01-research-cost-performance.md) の実行で得た生データと判断の根拠。後続ステップへの指示は各ステップのプラン本文へ反映済みで、このファイルは参照用。取得日は 2026-12-17。

## このファイルの位置づけ

Step1 本文の「調査結果」節は採用表の要約だけを持つ。ここには Pareto の生の表・全候補の一覧・入出力比の算出・コアごとの ID の出典を置く。Step2 で `registry/models.yaml` の初期値を書くときに数値を写す元にする。

## Pareto（`openrouter-models compare`、既定の 9 系統・下限 20）

入力単価軸（`compare --domains engineering`）:

| id                                | index | 入力 $/M | engineering |
| --------------------------------- | ----- | -------- | ----------- |
| qwen/qwen4-35b-a3b                | 25    | 0.02     | 32          |
| deepseek/deepseek-v4.1-flash-1214 | 41    | 0.03     | 45          |
| moonshotai/kimi-k3.1-pro          | 47    | 0.21     | 51          |
| google/gemini-4-hydrogen          | 54    | 1.50     | 60          |
| anthropic/claude-sonnet-5.5       | 55    | 2.00     | 59          |
| google/gemini-4-neon              | 62    | 3.00     | 67          |
| anthropic/claude-fable-5.2        | 65    | 8.00     | 73          |

出力単価軸（`compare --price completion --domains engineering`）:

| id                                | index | 出力 $/M | engineering |
| --------------------------------- | ----- | -------- | ----------- |
| qwen/qwen4-35b-a3b                | 25    | 0.14     | 32          |
| z-ai/glm-5.3-flash                | 28    | 0.24     | 34          |
| deepseek/deepseek-v4.1-flash-1017 | 32    | 0.25     | 37          |
| deepseek/deepseek-v4.1-flash-1214 | 41    | 0.46     | 45          |
| minimax/minimax-m4                | 47    | 3.10     | 51          |
| google/gemini-4-hydrogen          | 54    | 7.50     | 60          |
| anthropic/claude-sonnet-5.5       | 55    | 10.00    | 59          |
| google/gemini-4-neon              | 62    | 15.00    | 67          |
| anthropic/claude-fable-5.2        | 65    | 40.00    | 73          |

## Pareto 外の主な候補（同じ core の正規化・worst-case 単価）

| id                         | index | 入力 | 出力 | 備考                                                                                         |
| -------------------------- | ----- | ---- | ---- | -------------------------------------------------------------------------------------------- |
| openai/gpt-6.3-astra       | 64    | 16   | 60   | fable-5.2 に支配される                                                                       |
| google/gemini-4-carbon     | 60    | 4    | 20   |                                                                                              |
| anthropic/claude-opus-5.5  | 59    | 4    | 20   | carbon に僅差で支配される。Claude コア内では complex の最安                                  |
| openai/gpt-6.2-sol         | 57    | 4    | 15   |                                                                                              |
| openai/gpt-6.1-terra       | 51    | 2    | 7.5  |                                                                                              |
| minimax/minimax-m4         | 47    | 0.80 | 3.1  | 出力軸の Pareto                                                                              |
| anthropic/claude-haiku-5.5 | 37    | 0.50 | 2.5  | OpenRouter の値は 100K 超の override（worst-case）。Anthropic 直の 100K 以下は $0.10 / $0.50 |
| openai/gpt-6-luna          | 28    | 0.20 | 0.75 |                                                                                              |
| minimax/minimax-m3.1-flash | 29    | 0.15 | 0.6  | 現在の cline 例の ID                                                                         |
| openai/gpt-5.6-luna        | 24    | 0.40 | 1.8  | gpt-6-luna に支配される。リポジトリ内で最多参照（44 件）                                     |
| google/gemini-3.8-flash    | 31    | 0.83 | 4.1  | aim の example                                                                               |

カタログの存在確認（同日）: `google/gemini-2.5-flash` は OpenRouter から消えていた（pwq / pwdo の example）。`google/gemini-2.5-flash-lite`・`openai/gpt-5-nano`・`openai/gpt-5-mini`・`openai/gpt-4o(-mini)` はまだ載っている。

## 入出力の比率（どちらの単価が効くか）

agentflow の実行記録が手元に無かった（`agentflow runs list --json` が空）ため、代わりに Claude Code の直近 200 セッション（`~/.claude/projects/*/*.jsonl`、9,573 応答）の `usage` を集計した。

- 入力（キャッシュなし）20K、キャッシュ書き込み 48.6M、キャッシュ読み 1,119M、出力 11.7M
- キャッシュ読みを入力単価の 0.1 倍、書き込みを 1.25 倍として入力換算すると約 173M。出力 1 トークンあたり入力約 14.8 トークン相当
- Claude の単価比（出力 = 入力の 5 倍）では費用の約 3/4 が入力側

→ コーディングエージェント用途では入力単価軸を主にし、同点に近いときだけ出力単価軸を見る。ブレンド単価の目安は `14.8 × 入力 + 出力`（キャッシュ割引はプロバイダで違うので目安）。例: kimi-k3.1-pro 11.2、minimax-m4 14.9、sonnet-5.5 39.6、opus-5.5 79.2。

## 役割の下限と採用（判断）

| 役割         | intelligence 下限 | Pareto 上の最安（OpenRouter）           | 理由                                                                                                                       |
| ------------ | ----------------- | --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| simple       | 35                | deepseek/deepseek-v4.1-flash-1214（41） | 25〜32 帯（qwen4-35b・glm-5.3-flash）は要約・定型でも品質が落ちる帯。41 が入出力どちらの軸でも Pareto に載り、単価差は僅少 |
| daily        | 45                | moonshotai/kimi-k3.1-pro（47）          | 出力軸では minimax-m4 だが、ブレンドでは kimi が安い                                                                       |
| complex      | 58                | google/gemini-4-neon（62）              | Claude コア内では opus-5.5（59）が入る境目。fable-5.2（65）は 2 倍の単価なので既定にはしない                               |
| long-context | （daily と同じ）  | —                                       | 候補がほぼすべて 1M 級になり、独立した役割として選ぶ意味が無くなった。Step2 で役割から外すか daily の別名にする            |

コアごとの採用は Step1 本文の採用表を正とする。

## コアごとの指定 ID の出典

- claude: claude-api スキル（キャッシュ 2026-11-03）の現行表。`claude-haiku-5-5`（1M、$0.10/$0.50、100K 超は $0.50/$2.50）・`claude-sonnet-5-5`（$2/$10）・`claude-opus-5-5`（$4/$20）・`claude-fable-5-2`（$8/$40）。いずれも 1M コンテキストなので `[1m]` エイリアスは不要になった可能性が高い（Step4 で実機確認）。Claude Code の `--model` は `fable`/`opus`/`sonnet` のエイリアスで最新を指す（`claude-cli-docs/output/help_result.yaml`）。エイリアスの解決先そのものは未実測で、agentflow のログ（`result.json` の `model`）で Step4 の実行時に確認する
- codex: 手元に `codex` が無く `codex debug models` で確かめられなかった。リポジトリ内の codex スキルは `gpt-5.6-luna` / `gpt-5.6-sol` のまま。Copilot と OpenRouter には `gpt-6-luna`・`gpt-6.1-terra`・`gpt-6.2-sol`・`gpt-6.2-astra` がある
- copilot / copilot_cli: `copilot-cli-docs/output/topics/config.txt` の `model` の列挙。`claude-haiku-5.5`・`claude-sonnet-5.5`・`claude-opus-5.5`・`gemini-4-hydrogen`・`gemini-4-neon`・`gpt-6.1-terra` などドット区切り。課金はプレミアムリクエストの倍率で、トークン単価ではない
- cursor: ユーザーのログイン後に `agent --list-models` で確認（2026-12-17）。スラッグは effort の接尾辞付き（`<model>-<low|medium|high|xhigh|max>`、Claude は `-thinking-` の有無も、`-fast` 版もある）。ハイフン区切りで、Claude は `claude-sonnet-5-5-*`、DeepSeek は `deepseek-v41-flash-1017-*` のように OpenRouter と表記が違う
  - 採用候補にあるもの: `claude-haiku-5-5-(thinking-)*`・`claude-sonnet-5-5-*`・`claude-opus-5-5-*`・`gemini-3.8-flash-*`・`gemini-4-hydrogen-*`・`gemini-4-neon-*`・`gpt-6.1-terra-*`・`gpt-6.2-sol-*`・`gpt-6.3-astra-*`・`gpt-6-luna-*`
  - 無いもの: `kimi-k3.1-pro`（`kimi-k3-*` だけ）・DeepSeek V4.1 Flash 1214（1017 だけ、32）・`claude-fable-5-2`（`claude-fable-5-thinking-*` だけ）
  - 最初の案（下限を満たす最安: haiku-5.5 / gemini-4-hydrogen / gemini-4-neon）はユーザー指定で取り消した。Cursor の Gemini 系に不具合報告があり、Claude / GPT 以外では自社モデルの composer と grok が別料金枠で使えるため
  - 確定: simple `composer-2.5`、daily `composer-2.5` か `grok-4.7-medium`、complex `claude-opus-5-5-high` か `gpt-6.2-sol-high`（または別の CLI）。composer・grok は OpenRouter で測れないので下限の対象外。`auto` は使わない
- cline: `cline-docs/output/llms-full.txt` の ClinePass 表。`cline-pass/deepseek-v4.1-flash`・`cline-pass/deepseek-v4.1-flash-1017`・`cline-pass/kimi-k3.1-pro`・`cline-pass/minimax-m3.1-flash` など。`deepseek-v4.1-flash`（無印）が 1214 版を指すかは未確認。実 API で確認済みなのは `minimax-m3.1-flash`（2026-12-16）だけ
- agy: 実 CLI で確認済みなのは `gemini-4-hydrogen(-low)`（2026-12-04）。`gemini-4-neon` は未確認
- OpenRouter 経由（aim / pwq / pwdo）: OpenRouter の ID をそのまま渡す。aim2 の example は接頭辞なしの ID（`gemini-2.5-flash`・`gpt-4o-mini`）でプロバイダ直の可能性があり、Step6 で README を読んで判断する。pwq / pwdo はブラウザ操作なので画像入力の対応を Step6 で確かめる

## リポジトリ内の現状（棚卸し）

`git grep --recurse-submodules` で `skills/**/output/**`・ロックファイル・`node_modules`・`plans/` を除いて 635 行。サブモジュール別では skills/plugins 274・tools/llm 127・tools/openrouter 69・workflow/agentflow 53・tools/browser 19・.github/workflows 19。

多い ID: `gpt-4o` 51・`gpt-5.6-luna` 44・`gpt-5-mini` 24・`claude-opus-5-5` 21・`claude-haiku-4.5` 13・`gemini-2.5-flash` 9・`claude-haiku-4-5(-20251001)` 14。tools/openrouter・tools/llm はテストの fixture が大半で、Step3 の `allow` 候補。

実設定（example・Actions）で見つかったもの:

- `.github/workflows/claude-issue-triage.yml` — `--model claude-sonnet-5`（旧世代）
- `.github/workflows/gaw-issue-triage.md`・`.pr_agent.toml`・`workflow/playwright-app/.env.example` — `gpt-5.6-luna`
- `tools/browser/pwq|pwdo/models.json.example` — `google/gemini-2.5-flash(-lite)`・`z-ai/glm-5.3-flash`・`openai/gpt-5-nano|mini`
- `tools/llm/aim/models.json.example` — `z-ai/glm-5.3-flash`・`google/gemini-3.8-flash`
- `tools/llm/aim2/models.json.example` — `z-ai/glm-5.3-flash`・`gemini-2.5-flash`・`gpt-4o-mini`
- `workflow/agentflow/config.example.toml` — `gpt-5.6-luna`（codex）・`claude-haiku-4.5`（copilot_cli）・`gpt-4.1`（copilot BYOK）・`cline-pass/minimax-m3.1-flash`・`gemini-4-hydrogen`
