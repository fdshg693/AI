---
type: Plan Step
status: ready
---

# Step 1: 退役・未登録 ID の仕分けと事前調査

## やること

`just models-check --warn-only` の出力（退役 47 件・未登録 40 種）を 1 件ずつ「置き換え（置き換え先つき）」「`allow`（理由つき）」「SSOT に足す」に仕分け、置き換え先が SSOT から決まらないもの（直 API の ID・ツール固有の制約）を調べる。結果は本ファイルの「調査結果」に要約し、Step2〜6 の「触るファイル」「決定事項」へ反映する。

## 調査観点

**A. 仕分け（既存コードの読み取りだけで決まるもの）**

- 退役 47 件と未登録 40 種を、出現ファイルごとに「置き換え／`allow`／SSOT 追加」に分ける。判定の基準:
  - 実際の出力の記録（`workflow/agentflow/.../copilot_cli/testdata/*.jsonl`）→ `allow`。`**/testdata/**` をテストのグロブとして `allow` に足すか、パス限定にするか
  - 日付付きの評価・検証記録（`cursor-cli-use/memos/*`・`cursor-cli-use/eval-logs/*`）→ `allow`（`ids` で限定）
  - ログ出力の例（`claude-code-debugging` の `claude-haiku-4-5-20251001` など）→ 今の Claude Code のログに出る ID の形で書き直すか、例として `allow` か
  - 上流ドキュメントの説明の抜粋（`openrouter-docs/references/*`・`cline-sdk-docs`・`kilo-agent-writer`）→ 上流の今の記述に合わせて直すか、上流の例として `allow` か
  - `maintenance/docs/model-selection.md` 自身の例（`claude-opus-4-8`・`o4-mini`）→ `allow`
  - aim の略記: 追跡されている `tools/llm/aim/models.json.example` は `glm-5.3-flash`・`gemini-3.8-flash` の 2 つだけで、ドキュメントにある `mini-m3`・`gpt-120b`・`glm-5.2`・`gpt-luna` は各自の gitignore 済み `models.json` にしか無い（ドキュメントと example が既に食い違っている）。`gpt-luna` は退役した `gpt-5.6-luna` を指すが、検査では拾えない。ドキュメント・スキル・スクリプトを example の略記（と SSOT のモデル）に揃えるか、example に略記を足すかを決める。略記を変えると `vscode-copilot-docs` の `generate_copilot_excerpt.py`・`verify_agent_relevance.py`（argparse の `choices` に略記を固定）が壊れる
  - aim の既定 `z-ai/glm-5.3-flash`（aim2・pwq の alias も同じ）は SSOT に無い。simple の `deepseek/deepseek-v4.1-flash-1214` に変えるか、SSOT に足すか
- `checker` の検出漏れ: `claude-3-7-sonnet-20250219`（aim2 の example）のような旧命名はパターンに当たらない。拾うようにパターンを足すか、Step4 で目視で直すだけにするかを決める

**B. 直 API の ID（Web 調査。`web-lookup` スキル）**

- OpenAI 直 API で `gpt-6.1-terra`・`gpt-6.2-sol` がそのままの ID で呼べるか（my-agents・pr-agent・aim2 の `provider: openai`・playwright-app の `AI_MODEL`）
- Google 直 API（aim2 の `provider: google`）での `gemini-3.8-flash`・`gemini-4-hydrogen` の ID
- pr-agent（`.pr_agent.toml` の `[config] model`）が受け付ける書式（litellm の `openai/...` 接頭辞の要否）。`.pr_agent.toml` には `fallback_models` が無いので、pr-agent の既定の fallback が古いモデルを指していないか（指していれば明示する）
- gh-aw の codex エンジンの `model` に `gpt-6.1-terra` を書けるか（codex エンジンは `OPENAI_API_KEY` で動くので、ChatGPT サブスクリプション向けの ID が API キーで通るか）

**C. ツール固有の制約（既存コード・README の読み取り）**

- pwq/pwdo: 入力はアクセシビリティ snapshot のテキストだけか、スクリーンショット（画像入力）も渡すか。画像を渡すなら画像入力対応モデルに限る。既定に求める文脈長（README の「長い snapshot を安く読む」）
- aim2: `models.json.example` の各 provider（`openrouter`・`google`・`openai`・`anthropic`・`ollama`）を残すか。ollama のローカル ID は検査対象外でよいか
- my-agents: `base_url` 省略時は OpenAI 公式 API（`my_agents/agent.py`）。既定値を OpenAI 直の ID にするか、OpenRouter 経由の例も README に足すか
- imagegen（`gemini-3-pro-image` など）・skills-site の埋め込み（`openai/text-embedding-3-small`）・要約（`minimax/minimax-m3`）: 役割外のモデルとして SSOT に載せるか `allow` か。載せる場合、`model_refresh_report.py` が `roles: []` のモデルを扱えるか。埋め込みを置き換えるなら既存索引の再生成が要る（Step6）

## 調査結果

（実行時に記入。仕分け表は progress/01-research-results.md に置き、ここには結論と後続ステップへの反映先だけを書く）

## 進め方

- **実行主体**: A と C は `Explore` サブエージェントに「出現箇所ごとの文脈（記録か、例か、既定値か）」の一覧作りだけを委任し、採否はメインが決める。B はメインが `web-lookup` で調べる。
- **TODO化**: A・B・C を各 1 TODO。最後に「後続ステップへの反映」を 1 TODO。
