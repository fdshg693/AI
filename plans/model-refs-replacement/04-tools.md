---
type: Plan Step
status: implementing-done
---

# Step 4: tools サブモジュール

## やること

`tools/` の CLI の既定値・example・README と、付属スキル（`tools/_plugin/my-tools/skills/`）の退役・古い世代の ID を置き換える。ツールごとに 1 コミット（tools サブモジュールの中）にし、最後にアンブレラでポインタを更新する。

## 読むべきファイル・実行推奨Grep

**置き換え先を決めるため（優先度: 高）**

- 読む: Step1 の「調査結果」 — OpenAI／Google 直 API の ID、pwq/pwdo の入力要件、aim2 の provider の扱い
- 読む: `tools/llm/my-agents/my_agents/agent.py`・`config.py` — `base_url` 省略時は OpenAI 公式 API、鍵は `OPENAI_API_KEY`
- 読む: `tools/browser/pwq/README.md`（「models.json」節）・`tools/browser/pwdo/README.md` — alias の役割（既定・一段上・最安）

**影響範囲を確認するため（優先度: 中）**

- Grep: `gpt-5.6-luna|gemini-2.5|gpt-4o|gpt-5-nano|gpt-5-mini|claude-3-7` を `tools/` 全体 — README・テストに既定値が書かれていないか
- 読む: 各ツールの `tests/` — example の内容や既定値を固定しているテストがあれば合わせる
- 読む: `tools/_plugin/my-tools/skills/aim-cli/SKILL.md` — aim の略記とエスカレーション方針（`gpt-luna` など）

## 触るファイル

### 変更

- **my-agents**: `tools/llm/my-agents/agents/{mslearn,tavily,time}_agent.yaml`（`model:`）、`my_agents/cli.py`（`new-agent --model` の既定値）、`AGENTS.md`（モデル例）、`tools/_plugin/my-tools/skills/my-agents/SKILL.md`。`gpt-5.6-luna` → `gpt-6.1-terra`、例の 2 つ目の `gpt-5.6-terra` → `gpt-6.2-sol`（`openai-api` surface。my-agents は Responses API なので terra のツール呼び出しが動く）
- **pwq/pwdo**: `tools/browser/pwq/models.json.example`・`README.md`、`tools/browser/pwdo/models.json.example`・`README.md`。alias を `ds-flash`（既定、`deepseek/deepseek-v4.1-flash-1214`）と `kimi`（一段上、`moonshotai/kimi-k3.1-pro`）の 2 つにし、`flash-lite`・`flash`・`glm-flash`・`nano`・`gpt-5-mini` は消す。入力はテキストだけ（pwq は 300K 文字で切る）なので画像入力・文脈長の制約は無い。pwdo の README・AGENTS.md は既に既定を `ds-flash` と書いているので、ID だけ新しくする（346・445 行のコスト出力の記録は allow 済み、触らない）
- **aim2**: `tools/llm/aim2/models.json.example`・`README.md`。provider ごとの例は残して ID を SSOT に揃える: openrouter `glm-5.3-flash` → `ds-flash`（`deepseek/deepseek-v4.1-flash-1214`、既定）、google `gemini-2.5-flash` → `gemini-3.8-flash`、openai `gpt-4o-mini` → `gpt-6.1-terra`、anthropic `claude-3-7-sonnet`（と日付付きの `claude-3-7-sonnet-20250219`。Step2 で検査が拾うようになった）→ `claude-haiku-5-5`。ollama の `llama3.2` は検査対象外なので残す。`src/cli.ts` のヘルプ例（212 行 `glm-5.3-flash`・213 行 `gpt-4o`・217 行 `claude-sonnet`）も example の alias に揃える。`tests/` は example を読まないので変えなくてよい
- **aim**: `tools/llm/aim/README.md`（`openai/gpt-oss-120b:free`）、`aim_cli.py`（ヘルプ文の略記の例）、`docs/library.md`、`tools/_plugin/my-tools/skills/aim-cli/SKILL.md`（エスカレーション表）、`models.json.example`。既定を `glm-5.3-flash`（`z-ai/glm-5.3-flash`、SSOT 外）から `ds-flash`（`deepseek/deepseek-v4.1-flash-1214`）に、エスカレーション先を `gemini-3.8-flash` から `kimi`（`moonshotai/kimi-k3.1-pro`）にする。README・`aim_cli.py`・`docs/library.md` の古い略記（`mini-m3`・`gpt-120b`・`glm-5.2`・`gpt-luna`）・`openai/gpt-oss-120b:free`（OpenRouter から消えた）・`minimax/minimax-m3` のログ例もこの 2 つに揃える。略記を変えたら skills 側の `vscode-copilot-docs` のスクリプト（Step5）とアンブレラの `maintenance/docs/aim-automation.md`・`tool-companion-skills.md`（Step3）も同じ回に揃える
- **アンブレラの docs**（Step3 から移した。各ツールと同じ回に直し、ポインタ更新のコミットに入れる）: `docs/topics/browser-automation/site-recon.md:25`（pwq の既定モデル。測定条件の表なので、当時の値を残して注記を足すか allow にするかをこの回に決める）は pwq/pwdo の回、`maintenance/docs/aim-automation.md`（古い略記の段階の説明 → `ds-flash` 既定・`kimi` エスカレーション）・`maintenance/docs/tool-companion-skills.md:18`（aim のエスカレーション例）は aim の回
- **openrouter**: 変更なし（`README.md:50` の `--id gpt-6` は部分一致フィルタで、Step2 で allow 済み）
- **imagegen**: 変更なし（Step2 で allow 済み）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                      | 理由                                                                                            |
| --------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| my-agents の既定は OpenAI 直のまま、SSOT の `openai-api` surface の ID にする                                                                             | `base_url` 省略時は OpenAI 公式 API。既定を OpenRouter に変えると鍵が変わり、既存利用者が壊れる |
| pwq/pwdo の alias 名（`flash-lite`・`flash`・`nano` など）はモデルに合わせて付け直してよいが、既定 alias の名前を変えるなら README の表とコマンド例も直す | alias はユーザーが `--model` で指定する名前                                                     |
| example・README の単価（`$0.10/M` など）は消し、openrouter-site を指す                                                                                    | overview の決定事項                                                                             |
| gitignore 済みの `models.json`・`.env` は書き換えない。example を変えたことはコミット本文に書く                                                           | 利用者の手元の設定                                                                              |

- `cli.py` の既定値を変えると `tests/` で固定値を見ているテストが落ちる可能性がある。`uv run --package my-agents pytest` 相当（ツールの AGENTS.md の手順）を回す。
- `tools/_plugin/my-tools/skills/` の SKILL.md を変えると `CATALOG.md` が再生成されるが、precommit-followups の Step3 が未完了の間はステージされず作業ツリーに残る。コミット後に `git status` で確かめ、残っていれば `git add` して追いのコミットにする（または生成スクリプトを先に流して一緒にステージする）。
- aim2 は TypeScript。テストは `pnpm` 経由（ツールの README の手順に従う）。
- pwq/pwdo の既定モデルを変えたら、実際に 1 回 `pwq` を動かして応答が返ることを確かめる（`OPENROUTER_API_KEY` がある場合のみ。無ければ progress に未確認と残す）。

## ルール更新ポイント

- `tools/llm/my-agents/AGENTS.md`・`tools/browser/pwq/README.md`・`tools/browser/pwdo/README.md`・`tools/llm/aim2/README.md`: モデルの選び方を説明している所に「既定は `registry/models.yaml` の役割に従う」の 1 行を足す。
- `tools/_plugin/my-tools/skills/` の SKILL.md を変えたら `meta.version` をバンプする（`just --justfile maintenance/scripts/justfile skill-version-bump`）。

## 進め方

- **実行主体**: メインエージェント。ツールごとの Grep による残りの洗い出しは `Explore` に委任してよい。
- **TODO化**: my-agents・pwq/pwdo（＋アンブレラの `docs/topics/browser-automation/`）・aim2・aim/openrouter の 4 TODO、各 1 コミット。最後にアンブレラで `git add tools` してポインタ更新を 1 コミット。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- Step3 より後に回したアンブレラの docs 3 か所を「触るファイル」に足した。
- 実行時の差分（詳細は [progress/04-tools-results.md](progress/04-tools-results.md)）: aim の略記変更に合わせて skills の `vscode-copilot-docs` を同じ回に直した（Step5 から前倒し）。`site-recon.md` は値を残して `allow` にした。aim-cli の SKILL.md は既にモデル表を持たず変更不要。pwdo の新しい `ds-flash` での実測は未取得で Step7 に足した。
