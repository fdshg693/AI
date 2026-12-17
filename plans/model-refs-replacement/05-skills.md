---
type: Plan Step
status: planning-breakdown
---

# Step 5: skills サブモジュールのスキル本文

## やること

`skills/plugins/` のスキル本文にある退役・古い世代の ID を、Step1 の仕分けに従って置き換える（`allow` にしたものは触らない）。スキルを変えたら `meta.version` をバンプし、生成物（`CATALOG.md` など）を追従させる。

## 読むべきファイル・実行推奨Grep

**仕分けと置き換え先を確認するため（優先度: 高）**

- 読む: Step1 の「調査結果」 — スキルごとの「置き換え／`allow`」の判定
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — スキル変更時の手順（バンプ・生成物）

**影響範囲を確認するため（優先度: 中）**

- Grep: `just models-check --warn-only 2>&1 | grep '^  skills/'` — 対象行の一覧
- 読む: `skills/plugins/ai-tools-knowledge/skills/CATALOG.md` の生成元（pre-commit の Task）— 手編集せず本文の変更で追従させる

## 触るファイル

### 変更

- **ai-tools-knowledge**:
  - `codex-cli-use/SKILL.md`（`gpt-5.6-luna` 8 件・`gpt-5.6-sol`）→ 文脈で `gpt-6.1-terra`（daily）か `gpt-6.2-sol`（complex）
  - `codex-sdk-use/SKILL.md`（`gpt-5.6-luna`・`gpt-5.4`）
  - `cline-cli-use/SKILL.md`（`cline-pass/glm-5.2`・`cline-pass/minimax-m3`・`cline-pass/kimi-k3`）→ SSOT の `cline` surface（`cline-pass/deepseek-v4.1-flash`・`cline-pass/kimi-k3.1-pro`）
  - `kilo-agent-writer/modes.md`・`subagents.md`、`cline-plugin-writer/plugin-reference.md`、`cline-sdk-docs/sdk-reference.md` — Step1 で「上流の例として `allow`」にしなかったもの
  - `vscode-copilot-docs/generate_copilot_excerpt.py`・`verify_agent_relevance.py` — argparse の `choices` に aim の略記（`gpt-120b` など）を固定している。Step4 で略記を変えた場合のみ、同じ回に揃える
  - `cursor-cli-use/README.md`（`grok-4.5-*`・`claude-sonnet-5-high`）→ SSOT の `cursor` surface。`memos/`・`eval-logs/` は `allow`（Step2）
  - `CATALOG.md` — 生成物。本文の変更で追従
- **cc-knowledge**:
  - `claude-code-debugging/hooks-logging.md`・`logs-and-settings.md`・`otel-reference.md`、`claude-settings/settings.md`（`claude-sonnet-5`・`claude-haiku-4-5*`）
  - `claude-code-openai-gateway/gateway/README.md`・`config.yaml`・`setup.md`（`gpt-5-mini` 19 件・`gpt-4o`）
  - `writing-hooks/hooks.md`（`claude-opus-5`）
- **topics**: `openrouter-docs/references/*.md` — Step1 で置き換えにしたものだけ

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                       | 理由                                                           |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------- |
| Claude Code のログ・設定の例は、今の Claude Code が実際に出す形（`claude-sonnet-5-5` など）に合わせる。形が確かめられないものは Step1 の結論どおり `allow` | 例が実物と違うと、スキルを読んだエージェントがログを誤読する   |
| 上流ドキュメントの要約は、上流の今の記述を確かめずに ID だけ差し替えない                                                                                   | 上流の例と食い違うと、スキルの「上流の説明」という前提が崩れる |
| プラグインごとに 1 コミット（ai-tools-knowledge・cc-knowledge・topics）                                                                                    | 途中で止めても意味のある単位にする                             |

- `meta.version` 以外のフロントマターを変えなくても、本文を変えたスキルはバンプが要る（`check_skill_version_bump.py`）。
- `CATALOG.md` などの生成物は手で直さない。ただし precommit-followups の Step3 が未完了の間は、pre-commit が再生成した `CATALOG.md` をステージせず、skills のプラグイン索引の検査が「unstaged or untracked index inputs」でコミットを止める。その場合は再生成された `CATALOG.md` を `git add` してから同じコミットをやり直す。

## ルール更新ポイント

- なし（スキル本文の例の更新のみ）。

## 進め方

- **実行主体**: メインエージェント。`claude-code-openai-gateway` の `gpt-5-mini` 19 件のような機械的な差し替えはサブエージェントへ委任してよい（置き換え先はメインが指定する）。
- **TODO化**: ai-tools-knowledge・cc-knowledge・topics の 3 TODO、各 1 コミット（skills サブモジュールの中）。最後にアンブレラで `git add skills` してポインタ更新。
