---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-classification.md](01-research-classification.md) — 退役・未登録 ID の仕分けと、置き換え先が決まっていない ID の事前調査
- [x] [02-ssot-groundwork.md](02-ssot-groundwork.md) — `registry/models.yaml` の整備（allow・直 API の surface・役割外の用途別モデル）
- [x] [03-umbrella.md](03-umbrella.md) — アンブレラの GitHub Actions・設定・docs の置き換え
- [x] [04-tools.md](04-tools.md) — tools サブモジュール（my-agents・pwq/pwdo・aim2 ほか）の置き換え
- [x] [05-skills.md](05-skills.md) — skills サブモジュールのスキル本文の置き換え
- [x] [06-workflow-and-others.md](06-workflow-and-others.md) — workflow（playwright-app ほか）・templates・site の置き換え
- [ ] [07-runtime-verification.md](07-runtime-verification.md) — model-selection-ssot から持ち越した実機確認（エイリアスの解決先・model-refresh の手動実行）。エイリアスと model-refresh は確認済み、pwdo の実測（`OPENROUTER_API_KEY` が要る）が残り
- [ ] [08-enforce.md](08-enforce.md) — 古い世代を `retired` に足し、pre-commit と CI で退役 ID を止める

# 古いモデル参照の順次置き換え 実装プラン - 概要

> ラフプラン: [rough/01-initial-idea.md](rough/01-initial-idea.md)。model-selection-ssot（完了・削除済み）の Step6 を引き継いだプラン。

## 要件

- `just models-check` で見つかる退役 ID（2026-12-17 時点で 47 件。ラフプランの 52 件から agentflow の Step4・5 分が減った）を、`registry/models.yaml` の採用モデルへ置き換えるか、理由付きで `allow` に入れて 0 件にする。
- 未登録 ID（40 種）のうち明らかに古い世代（`gpt-4o*`・`gpt-4.1`・`gpt-5-mini`/`nano`・`claude-sonnet-4-*`・`gemini-2.5-*` など）を置き換え、置き換えが済んだまとまりから `retired` に足す。
- 最後に pre-commit（`check_model_refs --staged`）と CI（`umbrella-check.yml` の `--warn-only` を外す）で退役 ID の再流入を止める。
- 1 サブモジュール（またはまとまり）= 1 コミットで進め、途中で止まってもそれまでの分が単独で意味を持つようにする。

## 実装ステップ

1. [01-research-classification.md](01-research-classification.md) — 仕分け表と、直 API の ID・ツールごとの制約の調査（サブエージェントへ委任可）
2. [02-ssot-groundwork.md](02-ssot-groundwork.md) — Step1 の結論を `models.yaml` と [model-selection](../../maintenance/docs/model-selection.md) に反映
3. [03-umbrella.md](03-umbrella.md) — `.github/`・`.pr_agent.toml`・`maintenance/docs/`・`docs/`
4. [04-tools.md](04-tools.md) — `tools/`
5. [05-skills.md](05-skills.md) — `skills/`
6. [06-workflow-and-others.md](06-workflow-and-others.md) — `workflow/`・`templates/`・`site/`
7. [07-runtime-verification.md](07-runtime-verification.md) — 他ステップと独立。鍵・ログインのある端末でいつでも実行してよい
8. [08-enforce.md](08-enforce.md) — Step3〜6 がすべて終わってから

Step3〜6 は Step2 の後なら順不同で進めてよい。ただし次の 2 か所はほかのステップの決定に依存するので、そのステップと同じ回に直す。

- Step3 の `docs/topics/browser-automation/`（pwq/pwdo）と aim の略記の記述 → Step4 の決定（Step3 を先に済ませたので Step4 に移した）
- `.github/workflows/skill-site.yml`（アンブレラ）→ Step6 の skills-site の決定

別プラン [precommit-followups](../precommit-followups/00-overview.md) とは依存を宣言しない（着手を止めるほどの関係ではない）が、次の 2 点で重なる。

- 同プランの Step3（`CATALOG.md` の再生成物がステージされない不具合）が未完了の間は、本プランの Step4・5 で SKILL.md を変えたコミットが止まる・取り残す。各ステップに回避手順を書いた
- 本プランの Step8 と同プランは同じ `maintenance/scripts/precommit/__main__.py` を触る。Step8 の着手時に同プランの進み具合を確かめる

## 主要な決定事項

| 決定                                                                                                                                                 | 理由                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 退役 ID の扱いは「置き換え」「`allow`（日付付きの記録・実出力の記録）」の 2 択にし、Step1 で 1 件ずつ決めてから手を付ける                            | 記録を書き換えると事実が変わる。仕分け前に置き換えると戻す作業が出る                                                                                                                                                                                                                                                                        |
| 直 API（OpenAI・Google・Anthropic）で使う ID は surface（`openai-api`・`google-api`）として `models.yaml` に足し、`verified_at` が付くまで推奨しない | 今の SSOT には `anthropic-api`・`claude`・`codex`・`openrouter`・`copilot`・`cline`・`agy`・`cursor` の surface はあるが、OpenAI 直・Google 直が無く、my-agents・pr-agent・aim2・playwright-app の置き換え先が SSOT から引けない（[model-selection](../../maintenance/docs/model-selection.md) の「`verified_at` の無い ID は推奨しない」） |
| 埋め込み・画像生成など役割の外のモデルは Step1 で「`models.yaml` に役割なしで載せる」か「`allow`」かを決める                                         | `roles` と `min_intelligence` は文章生成の知能指数で、埋め込み・画像生成には当てはまらない                                                                                                                                                                                                                                                  |
| 未登録 ID の `retired` 追加は、そのまとまりの置き換えが済んだ後（Step8 で一括、または各ステップの最後）                                              | 先に足すと `just models-check` が一斉にエラーになり、進捗が読めなくなる                                                                                                                                                                                                                                                                     |
| gitignore 済みの実体（`models.json`・`.env`・`config.toml`）は書き換えない                                                                           | 利用者の手元の設定。変更点はコミット本文で周知する                                                                                                                                                                                                                                                                                          |
| example・README には単価を書かず、SSOT と openrouter-site を指す                                                                                     | 単価は変わる。古い単価が残ると誤った判断を招く                                                                                                                                                                                                                                                                                              |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- なし（progress は実行時に作る）

### 変更

- `registry/models.yaml`、`maintenance/docs/model-selection.md`
- `.github/workflows/claude-issue-triage.yml`・`gaw-issue-triage.md`（`.lock.yml` は再コンパイル）・`umbrella-check.yml`、`.pr_agent.toml`
- `maintenance/docs/tool-companion-skills.md`・`aim-automation.md`・`lefthook-automation.md`、`maintenance/scripts/AGENTS.md`、`maintenance/scripts/precommit/__main__.py`、`docs/topics/browser-automation/*.md`
- `tools/llm/my-agents/`・`tools/browser/pwq`・`pwdo`・`tools/llm/aim2`・`tools/llm/aim`（`aim_cli.py` のヘルプ例・`docs/library.md`）・`tools/openrouter`、`tools/_plugin/my-tools/skills/`（my-agents・aim-cli）
- `skills/plugins/ai-tools-knowledge/skills/`（codex-cli-use・codex-sdk-use・cline-*・kilo-agent-writer・cursor-cli-use・vscode-copilot-docs のスクリプト）、`skills/plugins/cc-knowledge/skills/`（claude-code-debugging・claude-settings・claude-code-openai-gateway・writing-hooks）、`skills/plugins/topics/skills/openrouter-docs`
- `workflow/playwright-app/`、`templates/core/`（該当があれば）、`site/skills-site/`（該当があれば）

## ルール更新ポイント

- `maintenance/docs/model-selection.md`（Step2）: 直 API の surface と役割外モデルの扱い、`allow` の新しい項目の理由
- `maintenance/docs/model-selection.md`・`maintenance/docs/lefthook-automation.md`・`maintenance/scripts/AGENTS.md`（Step8）: pre-commit で退役 ID を止めること、CI がエラーになること。あわせて model-selection.md の「新しいモデル・ツールを足すとき」の順序（先に `retired` に足す → 後で直す）を、CI がエラーになる前提の順序に書き換える
- 各ツールの `AGENTS.md`/README（Step4・6）: モデルの選び方を説明している所は「既定は `registry/models.yaml` の役割に従う」と 1 行で指す

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。Step3〜6 はステップ内でさらに「1 サブモジュール（またはまとまり）= 1 コミット」の TODO に分ける。各ステップの実行主体は各ステップファイルの「進め方」節を参照。
- 複数セッションにまたがる前提。中断時は overview のチェックボックスと各ステップの `status` を正本にし、次に触るまとまりは `just models-check --warn-only` の出力で判断する。
