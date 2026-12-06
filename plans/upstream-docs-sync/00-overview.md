---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-generalize-and-rename.md](01-generalize-and-rename.md) — 改名し、対象を設定ファイルに出す（claude-code / claude-cli だけで今の動きを移す）
- [x] [02-research-ai-tools-generators.md](02-research-ai-tools-generators.md) — ai-tools-knowledge の取得スクリプトの出力・時刻行・前提 CLI を調べる
- [ ] [03-add-ai-tools-targets.md](03-add-ai-tools-targets.md) — ai-tools-knowledge の対象を設定ファイルに足す

# skill-maintenance を upstream-docs-sync へ汎用化する - 概要

## 要件

- `maintenance/plugin/skills/skill-maintenance`（`cc-knowledge` 専用）を、上流のドキュメント・CLI ヘルプのスナップショットに追随させる汎用スキル `upstream-docs-sync` にする。
- 対象（取得スクリプト・出力ファイル・候補を探すスキルの範囲）は設定ファイルで宣言し、スキル本文とスクリプトに対象固有の値を書かない。
- 起動時に対象 ID を受け取り、その対象だけを取得・差分化する。引数が無ければ対象の一覧を示して選ばせる。
- まず claude-code / claude-cli で今の動きを変えずに移し、次に ai-tools-knowledge の各ツールを足す。topics・cicd・others などは本プランの対象外（必要になったら同じ形で設定に足す）。

## 実装ステップ

1. [01-generalize-and-rename.md](01-generalize-and-rename.md) — 改名・設定ファイル化・参照の更新
2. [02-research-ai-tools-generators.md](02-research-ai-tools-generators.md) — 追加対象の取得スクリプトの調査（コードは書かない）
3. [03-add-ai-tools-targets.md](03-add-ai-tools-targets.md) — 調査結果をもとに対象を追加し、1 対象で通しで動かす

## 主要な決定事項

| 決定                                                                                                            | 理由                                                                                                                                                                                                                                                                                                              |
| --------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 新しい名前は `upstream-docs-sync`                                                                               | 「上流のドキュメント・ヘルプに追随する」ことが名前で分かる。`skill-maintenance` は広すぎて `skill-dogfooding`・`audit-skills` と区別がつかない                                                                                                                                                                    |
| 対象の宣言は `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（スキルの中）                          | このスキルしか読まない設定なので `registry/` に置くほどではない。`tomllib` で読めるので、スクリプトを標準ライブラリだけに保てる                                                                                                                                                                                   |
| 起動時の動的コンテキストは「対象の一覧表示」だけにし、取得は対象 ID を付けて Bash で走らせる                    | 対象が十数件に増えると、起動のたびに全取得するのは遅く、CLI 未導入の失敗も並ぶ。`!` コマンドに `$ARGUMENTS` が展開されるかに依存しない                                                                                                                                                                            |
| 状態とdiffの置き場を対象ごとに分ける（`state/<id>/`、`temp/upstream-docs-sync/diff/<id>/`）                     | 対象ごとに独立に走らせても、他の対象の前回値・差分を消さない                                                                                                                                                                                                                                                      |
| `state/` は gitignore し、git の追跡から外す（ユーザー決定）                                                    | `claude-code-full-reference.snapshot` は約 10MB で実行のたびに丸ごと書き換わり、同じ内容を skills 側の `output/llms-full.txt` でも追跡している。端末ごとに基準はずれるが、初回は pull 済みの output を基準にするので実害は小さい。困ったら「ハッシュと基準コミットだけ持ち、本文は git 履歴から取り出す」形に移る |
| 現状のずれ: SKILL.md は「gitignore 済み」と書くが実際は 3 ファイルとも追跡されている                            | `.claude/.gitignore` の `skills/skill-maintenance/state/` は旧パスの残骸で何も無視していない。Step1 で残骸を消し、正しいパスで無視する                                                                                                                                                                            |
| 対象のスキル（`claude-cli-docs`・`claude-code-docs` など）はフロントマターの `requires_skills` にも列挙し続ける | `rank_skill_risk.py` の依存解決とスキル・ツールの関係グラフは `requires_skills` だけを見る。対象を足すたびに `meta.version` を上げる手間は受け入れる                                                                                                                                                              |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`

### 変更（改名による移動を含む）

- `maintenance/plugin/skills/skill-maintenance/` → `maintenance/plugin/skills/upstream-docs-sync/`（`SKILL.md`・`README.md`・`scripts/refresh_and_diff.py`。`state/` は追跡から外し、手元のファイルだけ移す）
- `.gitignore`（`state/` を無視する行を足す）
- `maintenance/docs/skill-improving-meta-skills.md`
- `maintenance/docs/skill-risk-maintenance.md`（と、その description から生成される `maintenance/docs/index.md`）
- `skills/plugins/cc-knowledge/skills/writing-skill-web/README.md`（skills サブモジュール）
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（棲み分けへの言及）
- `.claude/.gitignore`（`state/` の旧パスの残骸）

## ルール更新ポイント

- `maintenance/docs/skill-risk-maintenance.md` の棲み分け表（Step1）: 行の名前と「`cc-knowledge` だけ」の記述を、`targets.toml` で宣言した対象へ追随する説明に直す。
- `maintenance/docs/skill-improving-meta-skills.md` のメタスキル一覧（Step1、Step3 で対象範囲を追記）。
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md` の棲み分けへの言及（Step1）。
- `.gitignore` と `.claude/.gitignore`（Step1）: 残骸の行を消し、`maintenance/plugin/skills/upstream-docs-sync/state/` を無視する。
- 新しい対象を足す手順（`targets.toml` に 1 ブロック足す）は、スキルの `README.md` に書く（Step1）。ルールファイルは新設しない。

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。Step1 完了時点で一度コミットし（アンブレラ + skills サブモジュールの 2 段階）、Step2・3 はそのあとに進める。
