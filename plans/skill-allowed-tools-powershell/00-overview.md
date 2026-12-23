---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-research-reproduce.md](01-research-reproduce.md) — 止まることの再現と、`PowerShell(...)` の書き方が効く範囲の確認
- [x] [02-single-cli-skills.md](02-single-cli-skills.md) — 単体の CLI を呼ぶスキルに `PowerShell(...)` を足す
- [x] [03-script-skills-and-guidance.md](03-script-skills-and-guidance.md) — 同梱スクリプトを呼ぶスキルへ広げ、書き方の規約を残す

# スキルの allowed-tools を PowerShell からの起動にも効かせる 実装プラン - 概要

## 要件

- Windows の Claude Code が PowerShell ツールからコマンドを起動しても、スキルの `allowed-tools` による事前許可が効くようにする。
- 許可するコマンドの範囲は、今の `Bash(...)` と同じにとどめる。
- 今後のスキルでも同じ漏れが起きないよう、書き方を `writing-skill` に残す。

## 実装ステップ

1. [01-research-reproduce.md](01-research-reproduce.md) — 最小のスキルを `dontAsk` で動かし、許可の有無による違いを比べる。結果しだいで以降の範囲を変える
2. [02-single-cli-skills.md](02-single-cli-skills.md) — 効くことが確かめやすい単体の CLI から直す
3. [03-script-skills-and-guidance.md](03-script-skills-and-guidance.md) — `${CLAUDE_SKILL_DIR}` などのパスを含むスキルと、広い許可を持つスキルを扱う

## 対象の内訳

`allowed-tools` に `Bash(...)` を書いた `SKILL.md` は 43 件（2026-12-23。`.claude/skills/` のコピーは除く）。

| 群                            | 件数 | 例                                             | 扱い                                                                                                             |
| ----------------------------- | ---- | ---------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| 単体の CLI                    | 7    | `Bash(pyinspect *)`・`Bash(cline *)`           | Step 2。`pyinspect` を先に直し、任意のコードを動かせる残り 6 件はユーザーに確認してから                          |
| `${CLAUDE_SKILL_DIR}` を含む  | 26   | `Bash(python ${CLAUDE_SKILL_DIR}/*.py *)`      | Step 3。変数は置き換わると確認済み。本文で Claude に実行させるコマンドがあるものだけ。引用符の形を本文とそろえる |
| 広い許可・Bash 前提のコマンド | 5    | `Bash(git *)`・`Bash(uv run *)`・`Bash(npx:*)` | Step 3。1 件ずつユーザーに確認してから                                                                           |
| リポジトリ相対パス            | 5    | `Bash(python skills/plugins/.../*.py *)`       | 対象外。下の決定事項を参照                                                                                       |

## 主要な決定事項

| 決定                                                                                                                                  | 理由                                                                                                                                                 |
| ------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| Step 1 で再現しなければ、スキルは直さずに終える                                                                                       | 困らないなら、多数のスキルの版を上げる価値が無い                                                                                                     |
| `Bash(...)` は残し、同じ範囲の `PowerShell(...)` を並べる                                                                             | Git Bash・WSL・macOS では Bash ツールが使われる。`Bash` のルールは PowerShell ツールに効かず、逆も同じ                                               |
| 任意のコードを動かせる許可（`claude`・`agent`・`cline`・`pnpm dlx`・`uv run`・`npx`・`git`・`gh` など）は、足す前にユーザーに確認する | Bash では許可済みでも、許可を増やす変更であることは変わらない                                                                                        |
| リポジトリ相対パスの 5 件は対象から外す                                                                                               | 多くは本文のコマンドが `${CLAUDE_SKILL_DIR}` の絶対パスで、今の `Bash(...)` の相対パスとも一致しない。先に直すべきは相対パスのほうで、別の作業にする |
| `PowerShell(*)` や、元より広いパターンは使わない                                                                                      | 許可を増やすのは起動元のシェルだけにする                                                                                                             |
| 本文で「Bash ツールで実行する」と指示する案は採らない                                                                                 | 守られる保証が無く、Git Bash の無い端末では動かない                                                                                                  |
| `allowed-tools` の検査は作らない                                                                                                      | 足さないのが正しいスキル（広い許可など）もあり、機械的に合否を決められない。規約を書くだけにする                                                     |

## 実行中に判明した変更

- Step 1 で問題を再現し、`PowerShell(...)` を並べれば通ることを確かめた。Step 2・3 は行う（[結果](01-research-reproduce.md#実機の結果)）。
- ルールと本文でパスの引用符の有無が違うと、今の `Bash(...)` でも拒否される。該当する 15 件は、ルールのパスを引用符で囲んで本文に合わせる（2026-12-23 ユーザー決定。[Step 3](03-script-skills-and-guidance.md)）。
- Step 2 の残り 6 件と Step 3 の広い許可の 5 件は、すべて足すことをユーザーが認めた（2026-12-23）。Step 2 の 7 件は `PowerShell(...)` で許可されることを確かめた（[結果](02-single-cli-skills.md#結果)）。

- Step 3 で `okf-spec` と、`sharing-browser-with-user` の `powershell.exe` は対象から外した（[結果](03-script-skills-and-guidance.md#結果)）。

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- なし（Step 1 の試験用プラグインは scratchpad に作り、コミットしない）

### 変更

- `tools/_plugin/my-tools/skills/` の 2 件、`skills/plugins/` の 5 件の `SKILL.md`（Step 2）
- `tools/skill-tools/fb/skills/inspecting-python-libraries/` のフィードバック（Step 2）
- `plans/skill-dogfooding-fixes/rough/01-initial-idea.md`（Step 2。1 行の追記）
- `${CLAUDE_SKILL_DIR}` を含む 26 件のうち条件に合うものと、ユーザーが認めた広い許可の `SKILL.md`（Step 3）
- `skills/plugins/cc-knowledge/skills/writing-skill/skills-reference.md`・`bestpractices.md`・`SKILL.md`（Step 3）

## ルール更新ポイント

- `writing-skill` の `skills-reference.md` と `bestpractices.md`（Step 3）: `Bash(...)` と `PowerShell(...)` を並べる条件と、確かめた制限

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。Step 1 が終わるまで Step 2・3 に着手しない。
