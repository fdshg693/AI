---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-antigravity-memory.md](01-antigravity-memory.md) — antigravity-memory の周回
- [x] [02-cline-plugin-writer.md](02-cline-plugin-writer.md) — cline-plugin-writer の周回
- [x] [03-github-copilot-sdk-docs.md](03-github-copilot-sdk-docs.md) — github-copilot-sdk-docs の周回
- [x] [04-writing-copilot-instructions.md](04-writing-copilot-instructions.md) — writing-copilot-instructions の周回
- [x] [05-claude-cli-use.md](05-claude-cli-use.md) — claude-cli-use の周回
- [x] [06-downstream-stale-docs.md](06-downstream-stale-docs.md) — 周回中に見つけた対象外の古い記述をまとめて直す

# skill-risk 上位 5 件のドッグフーディング周回 - 概要

## 要件

- [skill-risk-maintenance](../../maintenance/docs/skill-risk-maintenance.md) の周回（選ぶ → 隔離 `claude -p` でドッグフーディング → 記録 → 改善）を、2026-12-22 時点のランキング上位 5 件に 1 件ずつ回す。
- 各周回の結果を台帳 `maintenance/skill-risk/dogfood.yaml` と `skill-tools feedback add` に残し、`needs-fix` なら裏の取れた問題だけを直してコミットし、台帳を `fixed` にする。
- 5 件はいずれも点数 146（high × 基準日から 42 日 + 依存先 2 件の変化 + 未ドッグフーディング）。

## 実装ステップ

各ステップの手順は [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節に従う。ステップファイルには、スキルごとに違う点（シナリオの狙い・許可・依存先・落とし穴）だけを書く。

1. [01-antigravity-memory.md](01-antigravity-memory.md) — `skills/plugins/ai-tools-knowledge/skills/antigravity-memory/SKILL.md`
2. [02-cline-plugin-writer.md](02-cline-plugin-writer.md) — `skills/plugins/ai-tools-knowledge/skills/cline-plugin-writer/SKILL.md`
3. [03-github-copilot-sdk-docs.md](03-github-copilot-sdk-docs.md) — `skills/plugins/ai-tools-knowledge/skills/github-copilot-sdk-docs/SKILL.md`
4. [04-writing-copilot-instructions.md](04-writing-copilot-instructions.md) — `skills/plugins/ai-tools-knowledge/skills/writing-copilot-instructions/SKILL.md`
5. [05-claude-cli-use.md](05-claude-cli-use.md) — `skills/plugins/cc-knowledge/skills/claude-cli-use/SKILL.md`
6. [06-downstream-stale-docs.md](06-downstream-stale-docs.md) — Step 1〜5 で見つけた、対象スキルの外の古い記述（他のドキュメント・サンプル）を最後にまとめて直す

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                                                                          | 理由                                                                                                                                                                                                                                                                   |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 対象はランキング上位 5 件に固定し、順番はランキング順                                                                                                                                                                                                                                                         | ユーザーが上位 5 件を選んだ。同点なので順番に意味は無いが、周回途中でランキングを取り直しても 5 件の点は変わらない（未周回のものは下がらない）                                                                                                                         |
| 1 ステップ = 1 周回 = 1 スキル。改善コミットもスキルごとに分ける                                                                                                                                                                                                                                              | skill-dogfooding の「1 周で複数のスキルを直さない」。どの改善が効いたか分からなくなるため                                                                                                                                                                              |
| 判定 `ok` のスキルは直さずに台帳だけ書いて次へ進む                                                                                                                                                                                                                                                            | 改善はドッグフーディングで裏の取れた問題だけが対象。ついでの書き換えはしない                                                                                                                                                                                           |
| `needs-fix` を直さずに止める場合も台帳は `needs-fix` で残す                                                                                                                                                                                                                                                   | 次回のランキングで上位に残り、引き継ぎになる                                                                                                                                                                                                                           |
| 上流の仕様変更が原因と分かったら、その上流が `upstream-docs-sync` の対象（`antigravity-docs`・`cline-docs`・`github-copilot-docs`・`claude-cli`・`claude-code` など。`vscode-copilot-docs`・`github-copilot-observability-docs` は対象外）なら先にそちらで差分を取ってよい                                    | [skill-risk-maintenance「他のメタスキルとの棲み分け」](../../maintenance/docs/skill-risk-maintenance.md#他のメタスキルとの棲み分け)。スナップショット（`output/`）は gitignore なのでコミットは無い。sync が他スキルを直した場合は、このプランの改善コミットに混ぜない |
| 依存先 docs スキルのスナップショット（`output/`）は、gitignore で端末ごとのもの（`antigravity-docs`）と `skills` で追跡されているもの（`cline-docs`）がある。比べる前に存在と取得日時を確かめ、無ければ同梱の取得スクリプトで作る。追跡されているものを取り直した差分は改善コミットに混ぜず、比べ終えたら戻す | この端末には `antigravity-docs/output/` が無い。古さの分からないスナップショットとの比較は根拠にならない                                                                                                                                                               |
| 台帳は判定に関係なく、記録のたびにアンブレラでコミットする（`ok`・`needs-fix` も）                                                                                                                                                                                                                            | 同じ台帳を `plans/repo-learning-coach` も書く。早めにコミットして競合を減らす（コミット前に pull）                                                                                                                                                                     |
| スクリプトは `maintenance/plugin/skills/skill-dogfooding/scripts/` のフルパスで呼ぶ                                                                                                                                                                                                                           | `${CLAUDE_SKILL_DIR}` は `claude --plugin-dir ./maintenance/plugin` で `/skill-dogfooding` を呼んだセッションでしか展開されない                                                                                                                                        |
| ドッグフーディングの `--add-dir` は WSL のパス（`/home/seiwan/C/AI`）を使う                                                                                                                                                                                                                                   | skill-dogfooding 本文の例 `C:/C/ai` は Windows 端末のもの                                                                                                                                                                                                              |

## 変更/新規ファイル一覧

（各ステップで実際に変わるのは `needs-fix` だった場合のみ。詳細は各ステップ）

### 新規

- なし（`skill-tools feedback add` の保存先 `tools/skill-tools/fb/` は gitignore 済み）

### 変更

- `maintenance/skill-risk/dogfood.yaml` — 5 件ぶんのエントリ（`record_dogfood.py` で書く。手編集しない）
- 対象 5 スキルの `SKILL.md`（と同じディレクトリの参照ファイル）— `needs-fix` のときだけ。`meta.version` を上げる
- `skills`（サブモジュールのポインタ）— 改善コミットがあったとき
- Step 6 の対象一覧に載ったファイル（`agent-compat/docs/differences/antigravity.md`・`.agents/README.md` など）
- `agent-compat`（サブモジュールのポインタ）— Step 6 で中を直したとき
- `skills/plugins/<plugin>/skills/CATALOG.md`・`.claude-plugin/skill-catalog.json` など — `SKILL.md` のコミット時に pre-commit が再生成するもの（description を変えたとき特に）

## ルール更新ポイント

- 書き方の規則は追加しない（正本は [writing-skill](../../skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md)。skill-dogfooding の「やらないこと」）。
- 周回の進め方そのものに不具合（`run_dogfood.py` の引数、本文の手順の古さ、WSL で通らない例など）を見つけたら、このプランでは直さない。完了記録（`progress/`）に書き残し、`skill-dogfooding` 自体を対象にした別の周回として扱う。既知のもの:
  - 本文の `--add-dir C:/C/ai` が Windows のパス
  - `run_dogfood.py` の拒否リストが入れ子の `claude`（`--dangerously-skip-permissions` など）を止めない。`--max-budget-usd` は内側の `claude -p` に効かない（Step 5）
  - `disable-model-invocation: true` のスキルをスラッシュコマンドで起動すると、`run_dogfood.py` は Skill ツールの呼び出しが無いので `NOT INVOKED` と出す（Step 5）

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。各ステップ内は「シナリオ作成 → 実行 → 記録 → 改善 → 台帳 fixed」を 1 周として追う。
- **中断と再開**: 台帳がそのまま進捗になる（`dogfood.yaml` にエントリがあるスキルは周回済み）。再開時は台帳と各ステップの `status` を見る。
- **前提確認（Step 1 の前に 1 回）**: アンブレラと `skills` が作業ブランチ（この端末は `wsl`）にいること（detached HEAD なら `wsl` に戻す。`main` には切り替えない）、`claude --version`、`skill-tools --version`、`just --justfile maintenance/scripts/justfile skill-risk --top 5` で上位 5 件の顔ぶれが変わっていないこと（点数は日ごとに上がるので比べない）。
- **対象外の発見**: 周回中に対象スキルの外で古い記述・食い違いを見つけたら直さず、[06-downstream-stale-docs.md](06-downstream-stale-docs.md) の対象一覧に根拠と一緒に追記する。
- **各周回の TODO の共通部分**: シナリオ作成 / 実行 / 記録（feedback add + 台帳 + 台帳コミット）/ 改善とコミット（needs-fix のみ）/ 台帳 fixed + コミット / `skill-tools feedback resolve`（feedback add したとき）。ステップ側には固有の TODO だけを書く。

## 実行中に判明した変更

- Step 2 で `cline-docs/output/` が追跡されていると分かり、スナップショットの決定事項を直した。
- Step 6 を追加した。Step 1 で対象外の古い記述（`agent-compat/docs/differences/antigravity.md`・`.agents/README.md`）が見つかり、ついでの修正を周回に混ぜずに最後にまとめて直すため。
- Step 6 で Grep により `agent-compat/docs/differences/index.md` を対象に足した。完了記録と持ち越し（skill-dogfooding 自体の不具合）は [progress/06-downstream-stale-docs.md](progress/06-downstream-stale-docs.md)。
