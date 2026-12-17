---
type: Plan Step
status: implementing-done
---

# Step 2: `registry/models.yaml` の整備

## やること

Step1 の結論を SSOT に入れる。置き換え作業（Step3〜6）で使う置き換え先 ID を SSOT から引ける状態にし、`allow` に入れると決めた記録類を外して、`just models-check` の件数を「本当に直すべきもの」だけにする。

## 読むべきファイル・実行推奨Grep

**SSOT と検査の仕様を確認するため（優先度: 高）**

- 読む: `registry/models.yaml` — 冒頭コメント（`surfaces`・`allow`・`exception` の意味）
- 読む: `maintenance/docs/model-selection.md` — 「検査」節の表と `allow` の書き方、surface の `verified_at` の運用
- 読む: `maintenance/scripts/check/check_model_refs.py` — `_PATTERNS`（検出漏れを直す場合）、`roles` が空のモデルの扱い（`exception` があれば下限検査を飛ばす）

**影響範囲を確認するため（優先度: 中）**

- 読む: `maintenance/scripts/check/model_refresh_report.py` — 役割外のモデルを足したときにレポートが壊れないか
- 読む: `maintenance/scripts/check/test_check_model_refs.py`・`test_model_refresh_report.py` — パターンや `roles` の扱いを変えたら足すテストの書き方

## 触るファイル

### 変更

- `registry/models.yaml`（項目ごとの出現箇所は [progress/01-research-results.md](progress/01-research-results.md) の仕分け表で「allow」「SSOT」のもの）
  - `allow`: `**/testdata/**`（パス全体）。`ids` 限定で、`maintenance/docs/model-selection.md`（`o4-mini`・`claude-opus-4-8`）、`docs/topics/browser-automation/delegation.md`、`tools/browser/pwdo/README.md`（`deepseek/deepseek-v4-flash-0731`）、`tools/openrouter/README.md`（`gpt-6`）、`tools/llm/imagegen/**`（画像モデル 3 つ）、skills の cursor-cli-use（`README.md`・`memos/**`・`eval-logs/README.md`）、claude-code-debugging（`hooks-logging.md`・`logs-and-settings.md` の `claude-haiku-4-5-20251001`、`otel-reference.md` の `claude-haiku-4-5`）、上流の例（openrouter-docs の `references/**`、cline-sdk-docs・cline-plugin-writer・kilo-agent-writer・codex-sdk-use の `gpt-5.4`）。既存の `workflow/agentflow/AGENTS.md` の `ids` に `cline-pass/minimax-m3` を足す
  - surface: `gpt-6.1-terra`・`gpt-6.2-sol` に `{ core: openai-api, verified_at: 2026-12-17, how: OpenAI model page }`、`gemini-3.8-flash`・`gemini-4-hydrogen` に `{ core: google-api, verified_at: 2026-12-17, how: Gemini API models page }`
  - 役割外: `text-embedding-3-small`（`roles: []`・`exception`・`openrouter` は書かない・`surfaces: [{ core: openrouter, id: openai/text-embedding-3-small }]`）
- `maintenance/docs/model-selection.md` — 新しい surface の core 名（`openai-api`・`google-api`）と、役割外モデルの扱い（埋め込みは `openrouter` を書かず surface にだけ書く、画像生成は allow）を追記
- `maintenance/scripts/check/check_model_refs.py`・`test_check_model_refs.py` — 世代先頭の旧命名 `claude-<数字>-…`（`claude-3-7-sonnet-20250219` など）を拾うパターンを足す。増える出現は aim2（Step4 で置き換え）と openrouter-docs の上流例（`ids` で allow）だけの見込み

## 決定事項・注意点／落とし穴

| 決定                                                                                                        | 理由                                                          |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `allow` はできるだけ `ids` で限定する。パス全体を外すのはテストデータ（`**/testdata/**`）だけ               | パス全体を外すと、そのファイルに後から入った退役 ID も見逃す  |
| `allow` に足したパスは、どれも追跡ファイルに当たることを `just models-check` の「古い allow」警告で確かめる | グロブの書き間違いは黙って何も外さない                        |
| 検出パターンを足すと未登録・退役の件数が増える。増えた分は Step1 の仕分け表に追記してから先へ進む           | Step3〜6 の範囲が実行時にずれるのを防ぐ                       |
| `retired` はこのステップでは足さない                                                                        | 置き換え前に足すとエラーが一斉に増える（overview の決定事項） |

- `models.yaml` の冒頭コメントは英語。追記も英語で書く。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`: 「surface の core 一覧」に `openai-api`・`google-api` を足し、「役割外のモデル」の扱い（Step1 の結論）を 1 段落で書く。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「allow の追加」「surface の追加」「役割外モデル（必要なら）」「検出パターン（必要なら）」を各 1 TODO、まとめて 1 コミット（アンブレラ）。最後に `just models-check --warn-only` の件数を progress に残す。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- 実行結果: 退役 47 → 36 件、未登録 40 → 21 種（旧命名パターンで aim2 の 2 種が増えた分を含む）。残りはすべて Step3〜6 の置換対象。詳細は [progress/02-ssot-results.md](progress/02-ssot-results.md)。
- 埋め込みの surface は `verified_at` を付けなかった（OpenRouter の embeddings 一覧で実際に確かめていないため。`how` に理由）。kilo-agent-writer の allow は `modes.md`・`subagents.md` の 2 ファイルを `kilo-agent-writer/*.md` の 1 項目にまとめた。
