---
type: Plan Step
status: implementing-done
---

# Step 7: 持ち越しの実機確認

## やること

model-selection-ssot から持ち越した 2 つの実機確認（1・2）を行い、`registry/models.yaml` の該当 surface に `verified_at` を書く。Step4 で既定が変わった pwdo の実測（3）も取り直す。

1. Claude Code のエイリアス（`haiku`・`sonnet`・`opus`）の解決先を agentflow で確かめる。あわせて `sonnet` が 1M コンテキストで動くこと（`[1m]` を消した前提）を確かめる。
2. `.github/workflows/model-refresh.yml` が main にマージされた後、`workflow_dispatch` で 1 回動かし、ジョブのサマリーにレポートが出ることを確かめる（2026-12-17 時点のデータなら issue は立たない）。
3. pwdo の既定 `ds-flash` の中身が `deepseek/deepseek-v4.1-flash-1214` に変わった（Step4）ので、`tools/browser/pwdo/AGENTS.md`「既定値を動かすとき」に従い `docs/topics/browser-automation/delegation.md` の実測（4 シナリオ × 3 回）と 3 経路の比較を取り直し、pwdo README の表を更新する。あわせて `pwq` を 1 回動かして応答が返ることを確かめる。`OPENROUTER_API_KEY` が要る（Step4 の端末には無かった）。

## 読むべきファイル・実行推奨Grep

**実行手順を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/AGENTS.md` — `agentflow minimal_agent` の実行方法と `result.json` の場所
- 読む: `.github/workflows/model-refresh.yml` — `workflow_dispatch` の入力と、issue を立てる条件
- 読む: `registry/models.yaml` の `claude` surface（`how:` に「resolved model not yet observed」とある 3 件）

## 触るファイル

### 変更

- `tools/browser/pwdo/README.md`「モデル別の成功率と対価」・`docs/topics/browser-automation/delegation.md` — やること 3 の実測結果（tools サブモジュールとアンブレラ）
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
- **TODO化**: 「エイリアス 3 件の確認と `verified_at`」「model-refresh の手動実行」「pwdo の実測の取り直し」の 3 TODO。前者は 1 コミット、後者はコミット無し（結果を progress に残す）。

## 実行中に判明した変更

- Step4 で pwq/pwdo の既定の ID が変わったため、やること 3（pwdo の実測の取り直し）を足した。
- 2026-12-17: やること 1 は完了（エイリアス 3 件とも SSOT の `name` に解決し、`verified_at` を付けた）。1M コンテキストは `minimal_agent` がプロンプトを argv で渡すため 128KB を超える入力を渡せず、`claude -p --model sonnet` に標準入力で渡して確かめた。費用は見積もり（約 $0.5）の約 4 倍の $2.09。詳細は [progress/07-runtime-verification-results.md](progress/07-runtime-verification-results.md)。
- やること 2 は完了（2026-12-17、PR #15 のマージ後に手動実行。success、issue は立たず）。詳細は progress。
- やること 3 は保留: この端末（WSL）に `OPENROUTER_API_KEY` が無く、`pwdo`/`pwq` も Windows 側の実行ファイルに解決される。鍵のある端末で行う。
- やること 3 は完了（2026-12-17、WSL に `@playwright/cli` 0.1.26 を入れて実行）。v4.1-1214 は S3・S4・long で 1/9 と落ち、旧 v4-0731 は同じ環境で 7/9 だったので、ユーザーの判断で **pwdo の既定を v4-0731 に戻した**（`registry/models.yaml` に `pwdo` 専用の例外 `deepseek-v4-flash` を追加、`model-selection.md` に扱いを 1 行追加）。サブエージェント経路は `pwdo` のモデルに依存しないので測り直さなかった。詳細は progress。
