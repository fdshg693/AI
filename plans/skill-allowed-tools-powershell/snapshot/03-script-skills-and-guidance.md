---
type: Plan Step
status: ready
---

# Step 3: 同梱スクリプトを呼ぶスキルへ広げ、規約を残す

> [02-single-cli-skills.md](02-single-cli-skills.md) の続き。Step 1 の条件 D の結果で範囲が変わる。

## やること

- 条件 D が許可された場合、`${CLAUDE_SKILL_DIR}` を含む 26 件のうち、本文で Claude に実行させるコマンドがあるものに、同じパターンの `PowerShell(...)` を足す。拒否された場合は、変数を含むルールだけを外し、`playwright-cli:*` や `just ...` のような変数を含まないルールは足す。
- 広い許可を持つ 5 件は、Step 2 の確認で認められたものだけ直す。
- `writing-skill` に書き方を足す。
- 変更した全件の `meta.version` を上げ、コミット後に `skill-tools skills sync` で `.claude/skills/` のコピーを更新する。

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
- 確認が要る 5 件（ユーザーが認めたものだけ）: `browser` の `using-playwright-cli`、`coding` の `gh-pr`、`web-lookup` の `web-lookup`、`doc-tools` の `doc-transcription`・`ja-proofreading`
- `skills/plugins/cc-knowledge/skills/writing-skill/skills-reference.md` — `allowed-tools` のシェルごとの書き方と制限
- `skills/plugins/cc-knowledge/skills/writing-skill/bestpractices.md` — チェックリストに 1 項目
- `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md` — `meta.version`

## 決定事項・注意点／落とし穴

| 決定                                                                                              | 理由                                                                        |
| ------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| 条件 D が拒否されても、`PowerShell(python *<スキル名>/*.py *)` のような代わりのパターンは使わない | 同じ名前のフォルダにある別のスクリプトまで許可してしまう                    |
| 起動時の注入（`` !`...` ``）でしかスクリプトを呼ばないスキルは直さない                            | 注入は既定で Bash で動くので、`PowerShell(...)` を足しても変わらない        |
| 26 件は手で 1 件ずつではなく、使い捨てのスクリプトで書き換えて差分を全件見る                      | 同じ形の変更が多い。スクリプトはコミットしない                              |
| `sharing-browser-with-user` の `Bash(powershell.exe ...)` は機械的に写さない                      | PowerShell ツールから起動する形が違う可能性がある。本文の手順を読んで決める |
| `playwright-cli:*` のような `:*` の書式はそのまま写す                                             | 書式の統一はこのプランの範囲外                                              |

- 広い許可の 5 件の論点: `npx:*`・`npm:*` は任意のパッケージを動かせる。`git *`・`gh *` は push や PR の操作まで、`uv run *` は任意の Python まで通す。`mkdir -p` は PowerShell では別のコマンドになるので写さず、`ja-proofreading` は `pnpm --dir` だけを候補にする。
- 相対パスの 5 件（`ai-tools-knowledge` の `cline-cli-docs`・`codex-cli-docs`・`cursor-docs`・`cursor-cli-docs`、`others` の `vscode-docs`）は対象外。完了時に、`${CLAUDE_SKILL_DIR}` への書き換えを別の作業としてユーザーに伝える。
- `ai-tools-knowledge` を直すときは、Step 2 で調べた Copilot での扱いに従う。
- auto モードは `python *` のようなインタプリタの許可を無視するので、確認は `dontAsk` で行う。
- コミットは `skills/` とアンブレラ（`maintenance/plugin/`）に分かれる。生成物の `CATALOG.md` は手でステージしない。

## ルール更新ポイント

- `skills-reference.md` の `allowed-tools`: Windows では PowerShell からも起動されるので `Bash(...)` と `PowerShell(...)` を並べること、つないだコマンドは全部が許可されていないと止まること、`${CLAUDE_SKILL_DIR}` が `PowerShell(...)` で使えるかの実測結果と Claude Code の版、ルールと本文で引用符とパスの形をそろえること、起動時の注入だけのスキルには `PowerShell(...)` が要らないこと
- `bestpractices.md` のチェックリスト: 「`Bash(...)` を書いたら、同じ範囲の `PowerShell(...)` も要るか確かめる」

## 進め方

- **実行主体**: メインエージェント。広い許可の 5 件は Step 2 の確認でまとめて質問済みのはずなので、答えに従う。
- **TODO化**: 「`${CLAUDE_SKILL_DIR}` のスキル」「広い許可の 5 件」「`writing-skill`」「`maintenance/plugin/` とポインタ更新」の 4 項目。直したものから `python` を呼ぶスキルを 1 件選び、Step 1 と同じ引数で許可が効くことを確かめてから完了にする。
