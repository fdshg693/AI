---
type: Plan Step
status: implementing-done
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
  - `codex-cli-use/SKILL.md`（`gpt-5.6-luna` 8 件・`gpt-5.6-sol`。frontmatter の `dependencies` も）→ `gpt-6.1-terra`（daily）／`gpt-6.2-sol`（complex）
  - `codex-sdk-use/SKILL.md` の選択表（279・280 行の `gpt-5.6-luna`・`gpt-5.6-sol`）。公式サンプルの `gpt-5.4` は Step2 で allow 済み、触らない
  - `cline-cli-use/SKILL.md`（`cline-pass/glm-5.2`・`cline-pass/minimax-m3`・`cline-pass/kimi-k3`）→ SSOT の `cline` surface。軽量は `cline-pass/deepseek-v4.1-flash`、通常・高度は `cline-pass/kimi-k3.1-pro`（3 段を 2 段にする。`cline-pass/minimax-m3` は 2026-12-16 に `model not found`）
  - `vscode-copilot-docs` のスクリプト・README は Step4 で aim と同じ回に直した。残りは `kilo-code-docs`・`cc-knowledge/.../writing-skill-web/scripts`・`topics/.../ccusage-docs` の `extract_doc_section.py` の docstring の `--model glm-5.2` を aim の新しい略記（`ds-flash`）に直すこと
  - `cursor-cli-use/SKILL.md:56` の段階表（`grok-4.5-xhigh`）→ `grok-4.7-medium`。README の確認表・`memos/`・`eval-logs/` は日付付きの記録として Step2 で allow 済み、触らない
  - `CATALOG.md` — 生成物。本文の変更で追従
- **cc-knowledge**:
  - `claude-code-debugging/logs-and-settings.md:148,149,152`・`claude-settings/settings.md:101,102` の設定キー表の「例」列（`claude-sonnet-5` → `claude-sonnet-5-5`、`claude-haiku-4-5` → `claude-haiku-5-5`）。実地検証のコマンド（`hooks-logging.md:291`・`logs-and-settings.md:46`）と観測したテレメトリ（`otel-reference.md:149`）は記録として Step2 で allow 済み、触らない
  - `claude-code-openai-gateway/gateway/README.md`・`config.yaml`・`setup.md`（`gpt-5-mini` 19 件 → `gpt-6.1-terra`、`openai/gpt-5-mini` → `openai/gpt-6.1-terra`、コメントの代替 `gpt-4o` → `gpt-6.2-sol`。`smoke-test.ps1`・`smoke-test.sh` も）
  - `writing-hooks/hooks.md:142`（汎用の例 `claude-opus-5` → `claude-opus-5-5`）
- **topics**: 変更なし（`openrouter-docs/references/*.md` は上流の例として Step2 で allow 済み）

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
- **TODO化**: ai-tools-knowledge・cc-knowledge（＋topics の `ccusage-docs` の docstring）の 2 TODO、各 1 コミット（skills サブモジュールの中）。最後にアンブレラで `git add skills` してポインタ更新。

## 実行中に判明した変更

- Step1 の仕分け（[progress/01-research-results.md](progress/01-research-results.md)）を受けて「触るファイル」の置き換え先・対象を確定した。
- Step4 で `vscode-copilot-docs` の aim 略記を前倒しで直した。残る aim 略記は `extract_doc_section.py` 3 本の docstring だけ。
- precommit-followups Step3 が未完了のため、`CATALOG.md` の再ステージに加え、別プラグインの未ステージ変更があるだけでもプラグイン索引の検査が止まった。プラグインごとのコミットでは、他プラグインの変更をいったん退避してからコミットした。詳細は [progress/05-skills-results.md](progress/05-skills-results.md)。
