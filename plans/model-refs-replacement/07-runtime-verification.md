---
type: Plan Step
status: planning-breakdown
---

# Step 7: 持ち越しの実機確認

## やること

model-selection-ssot から持ち越した 2 つの実機確認を行い、`registry/models.yaml` の該当 surface に `verified_at` を書く。

1. Claude Code のエイリアス（`haiku`・`sonnet`・`opus`）の解決先を agentflow で確かめる。あわせて `sonnet` が 1M コンテキストで動くこと（`[1m]` を消した前提）を確かめる。
2. `.github/workflows/model-refresh.yml` が main にマージされた後、`workflow_dispatch` で 1 回動かし、ジョブのサマリーにレポートが出ることを確かめる（2026-12-17 時点のデータなら issue は立たない）。

## 読むべきファイル・実行推奨Grep

**実行手順を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/AGENTS.md` — `agentflow minimal_agent` の実行方法と `result.json` の場所
- 読む: `.github/workflows/model-refresh.yml` — `workflow_dispatch` の入力と、issue を立てる条件
- 読む: `registry/models.yaml` の `claude` surface（`how:` に「resolved model not yet observed」とある 3 件）

## 触るファイル

### 変更

- `registry/models.yaml` — `claude` surface の `haiku`・`sonnet`・`opus` に `verified_at` と、`how:` に解決先（例: `resolves to claude-sonnet-5-5`）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                      | 理由                                                                         |
| ------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 解決先が SSOT の `name` と違ったら `verified_at` を付けず、`how:` に観測した解決先を書いて止める（SSOT の見直しは別判断） | エイリアスが古いモデルに解決するなら、エイリアスを既定にする前提自体が崩れる |
| 1M コンテキストの確認は、長い入力を 1 回通して `result.json` のトークン数が 200K を超えて成功すれば十分とする             | 厳密な上限の測定は目的ではない                                               |

- 1 は `ANTHROPIC_API_KEY` か Claude Code のログインがある端末でしか動かない。無ければこのステップは保留のまま他ステップを進めてよい（Step8 の前提ではない）。
- 1M コンテキストの確認は有料（API キーなら従量、サブスクリプションのログインでは追加利用枠が要る場合がある）。実行前にユーザーに確認する。
- 2 は `model-refresh.yml` が main に入っていることが前提。`wsl` ブランチから main へのマージはユーザーが行う。`gh workflow run model-refresh.yml` → `gh run watch`（`gh-pr` スキル）。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインエージェント（実行はユーザーの端末・認証に依存するため、鍵が無ければユーザーに実行を頼む）。
- **TODO化**: 「エイリアス 3 件の確認と `verified_at`」「model-refresh の手動実行」の 2 TODO。前者は 1 コミット、後者はコミット無し（結果を progress に残す）。
