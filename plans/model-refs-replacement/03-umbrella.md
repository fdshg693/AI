---
type: Plan Step
status: implementing-done
---

# Step 3: アンブレラの GitHub Actions・設定・docs

## やること

アンブレラ本体（サブモジュールを除く）の退役・古い世代の ID を置き換える。GitHub Agentic Workflows は `.md` を直したら `.lock.yml` を再コンパイルする。

## 読むべきファイル・実行推奨Grep

**置き換え先と書式を確認するため（優先度: 高）**

- 読む: Step1 の「調査結果」 — pr-agent・gh-aw codex エンジンに書ける ID の書式
- 読む: `.github/workflows/justfile` — `compile` レシピ（gh-aw の再コンパイル手順）

**影響範囲を確認するため（優先度: 中）**

- 読む: `.github/workflows/pr-agent.yml` — `.pr_agent.toml` の `model` が何の鍵で呼ばれるか（`OPENAI_KEY` 等）
- Grep: `just models-check --warn-only 2>&1 | grep -vE '^  (skills|tools|workflow|templates|site|agent-compat|infra|mcps|experiments)/'` — アンブレラ分だけを抜き出す

## 触るファイル

### 変更

- `.github/workflows/claude-issue-triage.yml` — `--model claude-sonnet-5` → `claude-sonnet-5-5`（直 API なので `verified_at` 付きの `anthropic-api` surface のフル ID にする。エイリアスにしない）
- `.github/workflows/gaw-issue-triage.md` — codex エンジンの `model: gpt-5.6-luna` → `gpt-6.1-terra`
- `.github/workflows/gaw-issue-triage.lock.yml` — `just --justfile .github/workflows/justfile compile` で再生成（手編集しない）
- `.pr_agent.toml` — `[config] model` → `gpt-6.1-terra`（OpenAI 直なので接頭辞なし）。`fallback_models = []` を明示する（pr-agent の既定の fallback は SSOT 外の `gpt-6-luna`。同じモデルでの再試行 `num_retries = 4` は既定で効く）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                              | 理由                                              |
| --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| `.lock.yml` は検査対象外（スクリプトに固定）だが、`.md` と食い違うと gh-aw が古いモデルで動く。必ず同じコミットで再コンパイルする | lock が実際に Actions で使われる                  |
| CI の実行結果はこのステップの完了条件にしない（PR を出したときに見る）                                                            | issue/PR のトリガーが無いと動かない               |
| `.lock.yml` の差分はモデル以外の行も見て、コンパイラの版の違いで変わった部分があればコミット本文に書く                            | `compile` は `gh aw` 拡張の今の版で全体を作り直す |

- `docs/` と `maintenance/docs/` の aim・pwq/pwdo の記述は Step4 の決定に依存する。Step4 より先に進める場合は、その 2 か所だけ Step4 の回に回す。
- `compile` には `gh aw` 拡張が要る。lock の 3 行目にある版（`gh extension install github/gh-aw --pin <版>`）に揃えてから、リポジトリルートで `gh aw compile <id> --strict` を叩く。`justfile` の `compile-one` は `.github/workflows/` で動くので workflow が見つからない。古い版の `compile` は失敗するうえ `agentics-maintenance.yml` などを消す
- `claude-issue-triage.yml` は `ANTHROPIC_API_KEY` を使う直 API。`claude-sonnet-5-5` の `anthropic-api` surface は `verified_at` 付きなので推奨できる。

## ルール更新ポイント

- なし（ルールファイルの規約は変わらない）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「GitHub Actions・`.pr_agent.toml`（lock 再コンパイル込み）」の 1 コミット。コミット後に `just models-check --warn-only` でアンブレラ分が減ったことを確かめる。docs の 3 か所は Step4 に移した。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- Step4 より先に着手したので、docs の 3 か所（`maintenance/docs/tool-companion-skills.md`・`aim-automation.md`・`docs/topics/browser-automation/site-recon.md`）は [04-tools.md](04-tools.md) の「触るファイル」に移した。
- ローカルの `gh aw` が v0.68.3 で lock（v0.82.13）より古く、コンパイルに失敗した。v0.82.13 に pin して再コンパイルし、lock の差分はモデル 4 行とハッシュ 1 行だけになった。
