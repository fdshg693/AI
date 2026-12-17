---
type: Rough Plan
status: drafting
---

# 古いモデル参照の順次置き換え ラフプラン

## 何がしたいか（ざっくり）

`just models-check`（完了済みのプラン model-selection-ssot で入れた検査。仕様は [model-selection](../../../maintenance/docs/model-selection.md)）で見つかった古いモデル ID を、`registry/models.yaml` の採用モデルへ順次置き換えたい。一度に全部ではなく、サブモジュールや用途ごとに少しずつ進める。最後に pre-commit と CI で退役 ID を止められる状態にする。

## 現状（2026-12-17 の `just models-check --warn-only`。`allow` は `plans/**` とテストだけ）

退役 ID が 33 ファイルに 52 件ある。

| まとまり                          | 主なファイル                                                                                                                     | ID                                                     |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------ |
| アンブレラの GitHub Actions・設定 | `.github/workflows/claude-issue-triage.yml`・`gaw-issue-triage.md`（`.lock.yml` は再コンパイル）・`.pr_agent.toml`               | `claude-sonnet-5`・`gpt-5.6-luna`                      |
| アンブレラの docs                 | `maintenance/docs/tool-companion-skills.md`                                                                                      | `gpt-5.6-luna`                                         |
| tools/my-agents                   | `tools/llm/my-agents/`（`agents/*.yaml`・`cli.py`・`AGENTS.md`）と `tools/_plugin/my-tools/skills/my-agents/SKILL.md`            | `gpt-5.6-luna`（既定値がコードにある）                 |
| tools/browser                     | `tools/browser/pwq`・`pwdo` の `models.json.example`・README                                                                     | `google/gemini-2.5-flash`（削除済み）                  |
| skills の本文                     | `ai-tools-knowledge` の `codex-cli-use`・`codex-sdk-use`（8+1 件）、`cc-knowledge` の `claude-code-debugging`・`claude-settings` | `gpt-5.6-luna`・`claude-sonnet-5`・`claude-haiku-4-5*` |
| workflow/agentflow                | `config.example.toml`・`AGENTS.md`（Step4 の範囲）、`dogfood/findings`（Step5 の範囲）、`cores/copilot_cli/testdata/*.jsonl`     | `claude-haiku-4.5` ほか                                |
| workflow/playwright-app           | `.env.example`・`scripts/internal/model_pricing.csv`・`scripts/vertical_slice/config.py`                                         | `gpt-5.6-luna`                                         |

退役ではないが SSOT に無い ID も 40 種ほどある（多い順に `gpt-5-mini` 19・`gpt-120b` 10（aim の別名）・`openai/text-embedding-3-small` 8・`cline-pass/glm-5.2` 6・`gpt-4o-mini` 6・`minimax/minimax-m3` 6・`z-ai/glm-5.3-flash` 6 …）。`gpt-4o`・`gpt-4.1`・`claude-sonnet-4-*`・`gemini-2.5-*` のように明らかに古い世代が混ざっている。

## 気になっている点・迷っている点

- **model-selection-ssot の Step6 との関係（決定済み）。** Step6（リポジトリ全体のモデル参照を SSOT に揃える）は同じ範囲なので、model-selection-ssot からは外し、このプランに移した（2026-12-17）。model-selection-ssot は Step7 まで実装して 2026-12-17 にプランを削除した（初版のスナップショットもあわせて削除。必要な項目は下に写してある）。
- **Step6 から引き継いだ項目。** 上の表に無いもの:
  - model-selection-ssot の Step7 から持ち越した確認: `.github/workflows/model-refresh.yml` を main にマージした後に `workflow_dispatch` で 1 回動かし、ジョブのサマリーにレポートが出ること（2026-12-17 時点のデータなら issue は立たない）を確かめる
  - Step4 から持ち越した実機確認: ANTHROPIC_API_KEY（または Claude Code のログイン）がある端末で `agentflow minimal_agent`（既定の `sonnet`）を 1 回実行し、`result.json` の `model` でエイリアスの解決先（`claude-sonnet-5-5` など）を確かめて、`registry/models.yaml` の claude surface に `verified_at` を書く。`haiku`・`opus` も同様。あわせて `sonnet` が 1M コンテキストで動くこと（`[1m]` を消した前提）を確かめる
  - aim2 の example は接頭辞なしの ID（`gemini-2.5-flash`・`gpt-4o-mini`）。プロバイダ直か OpenRouter かを `tools/llm/aim2/README.md` で確かめてから置き換える
  - `workflow/issue-to-pr/`・`workflow/claude-docker/`・`workflow/automation/` の `config.example.*`、`templates/core/plans/guides/claude-code-execution.md` などスキル・ドキュメント本文のモデル例
  - GitHub Agentic Workflows（`gaw-issue-triage.md`）を変えたら `.lock.yml` を再コンパイルする（`.github/workflows/justfile` の `compile`）
  - pre-commit に `check.check_model_refs --staged` の `Task` を足すとき（`maintenance/scripts/precommit/__main__.py`）、`maintenance/docs/lefthook-automation.md` にもジョブを書く
  - example や README には単価を書かず、SSOT と openrouter-site を指す。各ツールの `AGENTS.md`/README でモデルの選び方を説明している所は「既定は `registry/models.yaml` の役割に従う」と 1 行で指す
  - gitignore 済みの実体（`models.json` など）は書き換えない（利用者への周知はコミット本文で）。example を読むテストがあれば各ツールのテストを回す
- **置き換えか allow か。** 次はおそらく置き換えではなく `allow` に入れるもの。詳細プランで 1 件ずつ決める。
  - `copilot_cli/testdata/*.jsonl` は実際の出力の記録なので `allow`（`**/testdata/**` をテストのグロブに足すか）
  - `claude-code-debugging` の `claude-haiku-4-5-20251001` は Claude Code のログ出力の例。実際に今のログに出る ID に合わせるか、例として `allow` にするか
  - `cursor-cli-use/memos` のような日付付きの評価記録は当時の事実なので `allow`
- **未登録 ID をどこまで退役に入れるか。** `gpt-4o`・`gpt-4o-mini`・`gpt-4.1`・`gpt-5-mini`・`gpt-5-nano`・`claude-sonnet-4-*`・`gemini-2.5-*` などを `retired` に足すと、一斉にエラーになる。足すのは置き換えが済んだまとまりから、という順にしたい。
- **SSOT に正式に足すべきもの。** 埋め込み（`text-embedding-3-small`、skills-site で使用）、画像生成（`gemini-3-pro-image` など imagegen）、`gemini-4-hydrogen-low`（agy の effort 違い）は役割の外にある。`models.yaml` に「役割なしの用途別モデル」を持たせるか、`allow` で済ませるか。
- **置き換え先の選び方がツールで違う。**
  - my-agents は OpenAI 直か OpenRouter 経由かを先に確かめる（既定値がコードにあるのでテストを回す）
  - pwq/pwdo はブラウザ操作なので画像入力に対応するモデルに限る
  - Codex の例は `gpt-6.1-terra`（daily）か `gpt-6.2-sol`（complex）か、文脈で選ぶ
- **skills 本文の変更は `meta.version` のバンプが要る。** CATALOG.md は生成物なので本文を直せば追従するはず。
- **進める単位。** 「1 サブモジュール = 1 コミット」を基本にし、毎回 `just models-check` で件数が減ったことを確かめる。全部終わる前に止まっても、それまでの分は単独で意味があるようにしたい。
- **仕上げ。** 退役 0 件になったら、`precommit/__main__.py` に `check_model_refs --staged` の Task を足し、`umbrella-check.yml` の `--warn-only` を外す。未登録 ID もエラーにするかは、件数が十分減ってから考える（今のスクリプトには未登録をエラーにするオプションが無い）。

## 次にやること

1. ~~Step6 をこのプランに移すかを決める~~（移した。2026-12-17）
2. 上の「置き換えか allow か」を 1 件ずつ仕分ける（Explore サブエージェントに分類を任せてよい）
3. 未登録 ID のうち退役に入れるものと、SSOT に足すもの（埋め込み・画像生成など）を決める
4. まとまり（上の表の行）ごとにステップを切って [plan-writing.md](../../guides/plan-writing.md) の形で詳細プランにする
