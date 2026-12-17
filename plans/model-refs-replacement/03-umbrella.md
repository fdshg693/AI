---
type: Plan Step
status: planning-breakdown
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
- `maintenance/docs/tool-companion-skills.md` — aim のエスカレーション例（`gpt-5.6-luna`）。Step4 の aim の新しい段階（既定 `ds-flash` → `kimi`）に書き換える
- `maintenance/docs/aim-automation.md` — 古い略記（`mini-m3`・`gpt-120b`・`glm-5.2`・`gpt-luna`）の段階の説明を、Step4 の `ds-flash`（既定）→ `kimi`（エスカレーション）に書き換える
- `docs/topics/browser-automation/site-recon.md` — pwq の既定モデルの記述を Step4 の `ds-flash`（`deepseek/deepseek-v4.1-flash-1214`）に揃える（Step4 と同じ回に直す）。`delegation.md` の 52・54 行は評価結果の記録なので Step2 で allow 済み、触らない

## 決定事項・注意点／落とし穴

| 決定                                                                                                                              | 理由                                              |
| --------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| `.lock.yml` は検査対象外（スクリプトに固定）だが、`.md` と食い違うと gh-aw が古いモデルで動く。必ず同じコミットで再コンパイルする | lock が実際に Actions で使われる                  |
| CI の実行結果はこのステップの完了条件にしない（PR を出したときに見る）                                                            | issue/PR のトリガーが無いと動かない               |
| `.lock.yml` の差分はモデル以外の行も見て、コンパイラの版の違いで変わった部分があればコミット本文に書く                            | `compile` は `gh aw` 拡張の今の版で全体を作り直す |

- `docs/` と `maintenance/docs/` の aim・pwq/pwdo の記述は Step4 の決定に依存する。Step4 より先に進める場合は、その 2 か所だけ Step4 の回に回す。
- `compile` には `gh aw` 拡張が要る（無ければ `gh extension install` してから）。
- `claude-issue-triage.yml` は `ANTHROPIC_API_KEY` を使う直 API。`claude-sonnet-5-5` の `anthropic-api` surface は `verified_at` 付きなので推奨できる。

## ルール更新ポイント

- なし（ルールファイルの規約は変わらない）。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「GitHub Actions・`.pr_agent.toml`（lock 再コンパイル込み）」と「docs」の 2 コミット。各コミット後に `just models-check --warn-only` でアンブレラ分が減ったことを確かめる。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
