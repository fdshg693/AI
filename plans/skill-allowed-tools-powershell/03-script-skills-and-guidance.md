---
type: Plan Step
status: implementing-done
---

# Step 3: 同梱スクリプトを呼ぶスキルへ広げ、規約を残す

> [02-single-cli-skills.md](02-single-cli-skills.md) の続き。Step 1 で、`${CLAUDE_SKILL_DIR}` は `PowerShell(...)` でも置き換わると確かめた。

## やること

- ルールと本文で引用符の形が違う 15 件（下の一覧）は、今の `Bash(...)` のパスも `"${CLAUDE_SKILL_DIR}/*.py"` と囲んで本文に合わせる（2026-12-23 ユーザー決定）。本文の引用符を外す案は、空白を含むパスで動かなくなるので採らない。
- `${CLAUDE_SKILL_DIR}` を含む 26 件のうち、本文で Claude に実行させるコマンドがあるものに、同じ範囲の `PowerShell(...)` を足す。パスを囲むかどうかは、そのスキルの本文のコマンドに合わせる。
- 広い許可を持つ 5 件は、すべて直す（2026-12-23 ユーザーが承認）。`ja-proofreading` は `pnpm --dir` だけを足す。
- `writing-skill` に書き方を足す。
- 変更した全件の `meta.version` を上げ、コミット後に `skill-tools skills update <スキル名>` で `.claude/skills/` のコピーを更新する。

## 結果

2026-12-23、Claude Code 2.1.354。詳細は [progress/03-script-skills-results.md](progress/03-script-skills-results.md)。

- `${CLAUDE_SKILL_DIR}` を含むスキルと広い許可の 5 件のうち、`okf-spec` を除く全件に `PowerShell(...)` を足した。`okf-spec` は起動時の注入でしかスクリプトを呼ばない。
- 直したスキルから選んで `dontAsk` で動かし、PowerShell からのコマンドが許可されることを確かめた。
- `sharing-browser-with-user` の `powershell.exe` は、`PowerShell(...)` を書いても拒否されたので足していない。
- `*` が 2 つあるルールは引数なしのコマンドに一致しない（以前から）。範囲を広げない方針なので直さず、`writing-skill` に書いた。

## 読むべきファイル・実行推奨Grep

**対象を取り直すため（優先度: 高）**

- Grep: `^allowed-tools:.*Bash\(` を `SKILL.md` に対して（`.claude/` を除く） — 他のセッションがスキルを足している可能性があるので、43 件の内訳を取り直す
- Grep: `^allowed-tools:.*PowerShell\(` — Step 2 で直したものを除く

**規約の置き場所を確認するため（優先度: 中）**

- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/skills-reference.md` — frontmatter の表の `allowed-tools` の行と、文字列置換変数の節
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/bestpractices.md` — チェックリストの粒度

## 触るファイル

### 変更

- `${CLAUDE_SKILL_DIR}` を含む 26 件の `SKILL.md`（条件に合うものだけ）: `skills/plugins/` の `topics` 10・`browser` 3・`cc-knowledge` 4・`coding` 3・`ai-tools-knowledge` 2・`cicd` 2、`maintenance/plugin/skills/` 2
- 広い許可の 5 件（すべて承認済み）: `browser` の `using-playwright-cli`、`coding` の `gh-pr`、`web-lookup` の `web-lookup`、`doc-tools` の `doc-transcription`・`ja-proofreading`
- `skills/plugins/cc-knowledge/skills/writing-skill/skills-reference.md` — `allowed-tools` のシェルごとの書き方と制限
- `skills/plugins/cc-knowledge/skills/writing-skill/bestpractices.md` — チェックリストに 1 項目
- `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md` — `meta.version`

## 決定事項・注意点／落とし穴

| 決定                                                                                    | 理由                                                                        |
| --------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| 引用符の違いを `PowerShell(python *<スキル名>/*.py *)` のような広いパターンで吸収しない | 同じ名前のフォルダにある別のスクリプトまで許可してしまう                    |
| 起動時の注入（`` !`...` ``）でしかスクリプトを呼ばないスキルは直さない                  | 注入は既定で Bash で動くので、`PowerShell(...)` を足しても変わらない        |
| 26 件は手で 1 件ずつではなく、使い捨てのスクリプトで書き換えて差分を全件見る            | 同じ形の変更が多い。スクリプトはコミットしない                              |
| `sharing-browser-with-user` の `Bash(powershell.exe ...)` は機械的に写さない            | PowerShell ツールから起動する形が違う可能性がある。本文の手順を読んで決める |
| `playwright-cli:*` のような `:*` の書式はそのまま写す                                   | 書式の統一はこのプランの範囲外                                              |

- 本文がパスを引用符で囲み、ルールは囲んでいない 15 件: `topics` の `ai-sdk-docs`・`apify-docs`・`ccusage-docs`・`codegraph-docs`・`deepseek-harness-docs`・`langchain-docs`・`linear-docs`・`litellm-docs`・`vercel-docs`、`ai-tools-knowledge` の `ai-chat-apps`・`kilo-code-docs`、`browser` の `authoring-playwright-agents`・`searching-playwright-docs`・`using-playwright-cli`、`cicd` の `pr-agent-docs`。`searching-playwright-docs` は本文に両方の形が混ざっているので、本文もそろえる。`using-playwright-cli` は広い許可の 5 件にも入っている。
- 広い許可の 5 件の論点: `npx:*`・`npm:*` は任意のパッケージを動かせる。`git *`・`gh *` は push や PR の操作まで、`uv run *` は任意の Python まで通す。`mkdir -p` は PowerShell では別のコマンドになるので写さず、`ja-proofreading` は `pnpm --dir` だけを候補にする。
- 相対パスの 5 件（`ai-tools-knowledge` の `cline-cli-docs`・`codex-cli-docs`・`cursor-docs`・`cursor-cli-docs`、`others` の `vscode-docs`）は対象外。完了時に、`${CLAUDE_SKILL_DIR}` への書き換えを別の作業としてユーザーに伝える。
- `ai-tools-knowledge` も対象に含める（Copilot での扱いは [Step 2 の結果](02-single-cli-skills.md#結果)）。
- auto モードは `python *` のようなインタプリタの許可を無視するので、確認は `dontAsk` で行う。
- コミットは `skills/` とアンブレラ（`maintenance/plugin/`）に分かれる。生成物の `CATALOG.md` は手でステージしない。

## ルール更新ポイント

- `skills-reference.md` の `allowed-tools`: Windows では PowerShell からも起動されるので `Bash(...)` と `PowerShell(...)` を並べること、許可に無いコマンド（実測では `python -c`）をつなぐと全体が止まること（`Select-Object` へのパイプは通る）、`${CLAUDE_SKILL_DIR}` は `PowerShell(...)` でも置き換わること（Claude Code 2.1.354 で実測）、ルールと本文でパスの引用符の有無をそろえること（違うと `Bash(...)` でも拒否される）、起動時の注入だけのスキルには `PowerShell(...)` が要らないこと
- `bestpractices.md` のチェックリスト: 「`Bash(...)` を書いたら、同じ範囲の `PowerShell(...)` も要るか確かめ、パスの引用符を本文とそろえる」

## 進め方

- **実行主体**: メインエージェント。広い許可の 5 件は承認済みなので、改めて確認しない。
- **TODO化**: 「`${CLAUDE_SKILL_DIR}` のスキル」「広い許可の 5 件」「`writing-skill`」「`maintenance/plugin/` とポインタ更新」の 4 項目。直したものから `python` を呼ぶスキルを 1 件選び、Step 1 と同じ引数で許可が効くことを確かめてから完了にする。
