---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-agentflow-version.md](01-agentflow-version.md) — `agentflow --version` を足す
- [x] [02-registration.md](02-registration.md) — 登録・検査・自動バンプ・CI を `workflow/` に対応させる（アンブレラ）
- [ ] [03-plugin-and-skill.md](03-plugin-and-skill.md) — プラグイン `workflow-tools` とスキル `agentflow-cli` を作り、公開する
- [ ] [04-docs.md](04-docs.md) — 置き場所の基準と導入手順の文書を直す

# agentflow の使い方スキルと skill-tools でのインストール 実装プラン - 概要

## 要件

- `workflow/agentflow` に対応する使い方スキルを、`tools/_plugin/my-tools` と同じ形で `workflow/_plugin/` に置けるようにし、最初のスキル `agentflow-cli` を書く。
- `skill-tools install-tools agentflow` で `agentflow` コマンドを入れられ、`skill-tools install-skills agentflow-cli` でスキルを入れられる。
- マーケットプレイスと skills-site にも、既存の付属スキルと同じように載る。
- 登録済みなのに版数が自動で上がらない `agent-logs` も、自動バンプの対象にする。

### 対象外

- `automation`・`issue-to-pr`・`claude-docker`・`playwright-app` の登録とスキル化（器だけを用意し、必要になったら同じ手順で足す）
- タグ + GitHub Release（`release: true`）と、clone なしの git インストール
- agentflow のワークフロー・コア・設定の仕様変更

## 実装ステップ

1. [01-agentflow-version.md](01-agentflow-version.md) — 登録ツールに必須の `--version` を実装する（`workflow/` のコミット）
2. [02-registration.md](02-registration.md) — `registry/` と `maintenance/scripts`・CI を直す。ツールの登録だけ先にコミットする。`agent-logs` の版数の修正もここで行う（`agent-compat/` → アンブレラのコミット）
3. [03-plugin-and-skill.md](03-plugin-and-skill.md) — プラグインとスキルを書いてコミットし（`workflow/`）、`ai-tools.yaml` に登録して生成物とポインタをコミットする（アンブレラ）
4. [04-docs.md](04-docs.md) — 「workflow/ は登録しない・付属スキルを持たない」と書いた文書を新しい基準に直す（両方）

順番を守る。登録済み CLI の `--version` はテストが検査するので Step1 が先。プラグインの登録は実体のあるコミットをポインタが指してからなので、Step2 では `ai-tools.yaml` を触らない。

## 主要な決定事項

| 決定                                                                                                  | 理由                                                                                                                                                                             |
| ----------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `agentflow` は `workflow/agentflow` に置いたまま登録する。`tools/` へは移さない                       | `repo-tools.yaml` の `path` は `tools/` 以外も受け付け、`agent-compat/logs/agent-logs` の先例がある。移すと設定の解決順・uv / pnpm workspace・ドッグフーディングの前提まで変わる |
| スキルは `workflow/_plugin/workflow-tools/skills/` に置く。`my-tools` には入れない                    | 付属スキルは CLI と同じサブモジュールに置くのが現在の形（`tools/_plugin`・`agent-compat/_plugin`）。CLI とスキルを 1 コミットで直せる                                            |
| `workflow/` は「既定では登録しない。他のリポジトリから使うインストール型の CLI だけ登録する」に改める | 今の README と repo-layout は一律に登録しないと定めている。`agentflow` は他リポジトリで使う前提の単一コマンドになったが、`automation` などは手元で組み替えて使う性質のまま       |
| インストールの既定は `uv tool install --editable "workflow/agentflow[claude]"`                        | `config.example.toml` の見本モデルがすべて claude コア。実測で claude だけなら 332MB、4 つの extra 全部なら 946MB。ほかのコアは extra を足して入れ直す手順を案内する             |
| `agent-logs` の `--version` は `pyproject.toml` から読む形に直す                                      | 今は `__init__.py` に `0.1.0` を直書きしている。バンプだけ有効にすると、表示と版数が食い違って契約テストが落ちる                                                                 |
| `release` は付けない                                                                                  | `tool-release.yml` は `tools/` 以外の `release: true` をエラーにする。cline コアと見本ファイルは editable インストールでしか動かない                                             |
| スキルはインストールと設定作成を代行しない                                                            | [tool-companion-skills](../../maintenance/docs/tool-companion-skills.md) の責務の境界                                                                                            |

## 変更/新規ファイル一覧

### 新規

- `workflow/_plugin/workflow-tools/.claude-plugin/plugin.json`・`README.md`
- `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`・`README.md`
- `workflow/_plugin/workflow-tools/skills/CATALOG.md`（生成物）

### 変更（`workflow/`）

- `agentflow/src/agentflow/cli.py`・`test_cli.py`
- `agentflow/AGENTS.md`、`README.md`

### 変更（`agent-compat/`）

- `logs/agent-logs/agent_logs/__init__.py`・`logs/agent-logs/pyproject.toml`（自動バンプ）とテスト

### 変更（アンブレラ）

- `registry/repo-tools.yaml`・`registry/ai-tools.yaml`
- `maintenance/scripts/` の `precommit/__main__.py`、`skill/check/check_skill_repo_tools.py`、`skill/query/rank_skill_risk.py`、`plugin_meta/generate/generate_readme_tools_section.py`、`tests/`
- `maintenance/skill-risk/volatility.yaml`、`lefthook.yml`、`.github/workflows/skill-site.yml`・`umbrella-check.yml`
- `maintenance/docs/`・`maintenance/plugin/skills/`・`docs/integrations/`・`README.md`・`README_EN.md`（Step4）
- 生成物: ルートの `ai-tools.yaml`・`repo-tools.yaml`、`.claude-plugin/`、README のツール節、`uv.lock`（Step2 以降で `workflow/agentflow/` の版数が上がったとき）

## ルール更新ポイント

- `maintenance/docs/repo-layout.md`（Step4）: 置き場所の判定基準に「workflow 付属スキル」を足し、「ワークフロー」行の登録条件を改める
- `maintenance/docs/tool-companion-skills.md`・`repo-tools-config.md`（Step4）: `workflow/` を対象に含める
- `workflow/README.md`（Step4）: 「登録せず、付属スキルも持たない」を新しい条件に置き換える

## 進め方

- **TODO化**: 1 ステップ = 1 TODO。Step2 は「`agent-compat/` のコミット」と「アンブレラのコミット」、Step3 は「`workflow/` のコミット」と「アンブレラのコミット」の 2 つずつに分ける。
- 着手前にアンブレラ・`workflow/`・`agent-compat/` が作業ブランチにいることを確かめ（プラン作成時点で `agent-compat/` は detached HEAD。`just branch-switch` で揃える）、`uv run plans/snapshot_plan.py plans/agentflow-skill-and-install` で初版を凍結する。
- push・PR・main へのマージはユーザーの指示があってから行う。順番はサブモジュールが先。マーケットプレイスは `AI-workflow` の既定ブランチ（main）を指すので、`AI-workflow` の main に入るまで、マーケットプレイス経由では入らない。
