---
type: Plan Step
status: implementing-done
---

# Step 1: 改名し、対象を設定ファイルに出す

> [00-overview.md](00-overview.md) の続き。このステップでは対象を claude-code / claude-cli に限り、今の動き（取得・差分・要約・候補の絞り込み・更新の委譲）を変えずに移す。

## やること

- `skill-maintenance` を `upstream-docs-sync` に改名する（`git mv`）。
- `refresh_and_diff.py` から直書きの `targets` を消し、`targets.toml` から読む。対象 ID を引数で受け取り、その対象だけを処理する。引数なし（または `--list`）は対象の一覧を出すだけにする。
- `SKILL.md` の手順から cc-knowledge 固有の記述（CATALOG のパス、「CLI 由来なら claude-cli-* を優先」）を消し、`targets.toml` の値（`catalog`・`skills_dir`・`hint`）を使う形に書き換える。
- 改名に伴う参照を更新する。

## 読むべきファイル・実行推奨Grep

**今の動きを正確に移すため（優先度: 高）**

- 読む: `maintenance/plugin/skills/skill-maintenance/scripts/refresh_and_diff.py` — 前回値の扱い（初回は現行出力を基準にする）、`fetched_at` の除去、1 スクリプトが複数出力を書くときに 1 回だけ走らせる処理
- 読む: `maintenance/plugin/skills/skill-maintenance/SKILL.md` / `README.md` — 手順 3〜6 のサブエージェントへの指示と制約
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md` — フロントマター（`argument-hint`・`allowed-tools`・`meta`）の書き方

**影響範囲を確認するため（優先度: 中）**

- Grep: `skill-maintenance`（`plans/`・`temp/`・`maintenance/scripts/reorg/` を除く。`.claude/` のような隠しフォルダも含める）— 改名で直す参照の洗い出し。レビュー時点で `maintenance/docs/skill-improving-meta-skills.md`・`maintenance/docs/skill-risk-maintenance.md`（4 行目の description、81・85 行目）・`skills/plugins/cc-knowledge/skills/writing-skill-web/README.md`・`maintenance/plugin/skills/skill-dogfooding/SKILL.md`（31 行目と description の一般名詞としての用法）・`.claude/.gitignore`（17 行目）
- 読む: `maintenance/scripts/skill/query/rank_skill_risk.py` の `resolve_dependencies` — `requires_skills` を残す判断の根拠
- 読む: `registry/meta_field.yaml` — `meta` の各フィールドの意味（`requires_skills` を対象依存にしないかの判断）

## 触るファイル

### 新規

- `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — 対象ごとに `id`・`label`・`generators`（スクリプトのパスと引数）・`outputs`（差分を取るファイルと除外する時刻行の正規表現）・`skills_dir`・`catalog`・`hint`（候補を絞るときの優先方針）を書く。最初は `claude-code`（llms.txt・llms-full.txt）と `claude-cli`（help_result.yaml）の 2 件

### 変更

- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` — 設定の読み込み、対象 ID の引数、`--list`、取得せずに比べるだけの `--no-fetch`、出力ごとの時刻行パターン、`state/<id>/`・`temp/upstream-docs-sync/diff/<id>/`
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md` — 名前・description・`argument-hint`・`allowed-tools`・動的コンテキスト（一覧表示）・手順の汎用化（「制約」節の `output/help_result.yaml` などの直書きも `targets.toml` の outputs を指す形に）・取得の Bash は長い `timeout` か `run_in_background` で走らせる指示・`requires_skills` は対象のスキルを列挙したまま・`requires_repo_tools` を見直す・`meta.version` を上げる
- `maintenance/plugin/skills/upstream-docs-sync/README.md` — 対象の足し方、`state/` は gitignore 済みで端末ごとに持つこと（SKILL.md の「制約」節も同じ記述にそろえる）
- `maintenance/plugin/skills/upstream-docs-sync/state/` — 既存の 3 ファイルを `git rm --cached` で追跡から外し、手元のファイルは `state/claude-code/`・`state/claude-cli/` へ移す（移す先のファイル名はスクリプトの命名に合わせる）
- `.gitignore` — `maintenance/plugin/skills/upstream-docs-sync/state/` を足す
- `maintenance/docs/skill-improving-meta-skills.md`、`maintenance/docs/skill-risk-maintenance.md` — 名前と対象範囲の説明
- `skills/plugins/cc-knowledge/skills/writing-skill-web/README.md` — `skill-maintenance` への言及（skills サブモジュール内でコミット）
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md` — 棲み分けへのリンク文。description の「skill-maintenance cycle」は紛らわしいので言い換える（`meta.version` を上げる）
- `.claude/.gitignore` — `skills/skill-maintenance/state/` の残骸を消す
- `maintenance/docs/index.md` — `skill-risk-maintenance.md` の description を直したあと再生成する（手編集しない）

## 決定事項・注意点／落とし穴

| 決定                                                                                                 | 理由                                                                                                                                                           |
| ---------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1 つの取得スクリプトが複数の出力を書く場合は、設定で `generators` と `outputs` を分けて持つ          | `download_claude_code_reference.py` は llms.txt と llms-full.txt を 1 回で書く。今の「先頭 2 件だけ走らせる」ハードコードを設定で表す                          |
| 時刻行の除外パターンは出力ごとに設定する（既定は `fetched_at:`）                                     | ツールによって `generated_at` など別のキーを使う可能性がある（Step2 で確認）                                                                                   |
| `state/` の既存ファイルは中身を変えずに移す（追跡からは外すが、手元のファイルは消さない）            | 移したあとの `--no-fetch` で「変化なし」になることが、今の動きを保てた確認になる。手元のファイルを消すと初回の基準が output にすり替わり、未処理の差分が消える |
| `requires_skills` には対象のスキル（`claude-cli-docs` など）を列挙し続ける                           | 危うさランキングとスキル・ツールの関係グラフは `requires_skills` しか見ない。対象を足すたびに `meta.version` を上げる                                          |
| state のファイル名は label ではなく output のパスから決める                                          | label を変えたときに基準が見つからず、「今の output を基準にする」動きに黙って切り替わって差分が消えるのを防ぐ                                                 |
| 移行の確認は `--no-fetch`（取得せず、移した state と今の output の正規化後の内容を比べるだけ）で行う | 取得まで走らせると、スクリプトは最後に state を上書きする。要約・更新をせずに終えると、その間の上流の差分が二度と出てこない                                    |

- **パスの深さ**: `find_repo_root` は `parents[5]` の固定段数で決めている。フォルダ名を変えるだけなら段数は同じだが、移したあとに `--list` で動くことを確かめる。
- **スキル本文のパス**: 対象固有のパスは `targets.toml` だけに書く。SKILL.md には `${CLAUDE_SKILL_DIR}` からの相対参照と「設定の値を使う」という指示だけを書く。
- **取得の副作用**: `--force` で取得すると skills サブモジュールの `output/` も書き換わる。Step1 では取得を伴う実行をしないか、するなら手順 3〜6 まで通す本番の 1 回として扱う。
- **`allowed-tools` の一致**: モデルが Bash で叩くときは `${CLAUDE_SKILL_DIR}` が展開済みの絶対パスになる。そのパスと、引数なしの呼び出しが許可パターンに一致するかを確かめる。
- **Python の版**: `tomllib` は 3.11 以上。スクリプトは素の `python` で起動されるので、README に前提を一行書く。
- **ランキングの履歴**: `rank_skill_risk.py` は `git log --no-renames` で履歴を読むので、改名後は新しいスキルとして扱われる。影響は小さいので受け入れる。
- **旧作業フォルダ**: `temp/skill-maintenance/` は gitignore 済みの一時フォルダなので、移行後に消してよい。
- **他の端末**: 追跡から外すコミットを pull すると、他の端末では `state/` のファイルが消える（git が追跡を外したファイルを削除するため）。その端末の初回は output を基準にする動きになる。決定どおり受け入れる。
- **2 段階コミット**: `writing-skill-web/README.md` は skills サブモジュールの中。サブモジュールでコミットしてから、アンブレラでポインタを更新する。

## 検証

- `--list` で 2 対象が出る。
- `claude-code` と `claude-cli` をそれぞれ `--no-fetch` で走らせ、移した state と今の output が一致する（「Semantic changes: no」）。不一致なら state の移し方か命名を疑う。
- 取得を伴う通しの実行は、Step1 のコミット後に本番の 1 回として行う（手順 3〜6 まで通す）。
- `claude plugin validate ./maintenance/plugin --strict` が通る。
- Grep `skill-maintenance` で、意図して残すもの（`plans/`・`maintenance/scripts/reorg/` の履歴）以外にヒットしない。

## ルール更新ポイント

- `maintenance/docs/skill-risk-maintenance.md` の棲み分け表と 85 行目の説明を新しい名前・範囲に直す。
- `README.md`（スキル内）に「対象の足し方」の節を新設する。
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md` の棲み分けへの言及を新しい名前にする。
- `.gitignore` に `state/` を足し、`.claude/.gitignore` の残骸を消す。

## 進め方

- **実行主体**: メインエージェントがそのまま進める（触るファイルが互いに依存し、判断を伴うため）。
- **TODO化**: (1) 設定ファイルとスクリプト、(2) SKILL.md・README、(3) 参照の更新と検証、の 3 項目。最後にまとめて 1 コミット（+ サブモジュールのコミット）。

## 実行中に判明した変更

- 生成スクリプトが失敗したときは `state/` を書き換えないようにした（旧スクリプトは失敗時も今の出力で上書きし、未処理の差分を失いえた）。差分ファイルは従来どおり書き出す。
- 差分ファイル名も出力のパスから決める（`skills_dir` からの相対パスの slug。例: `claude-code-docs-output-llms-txt.diff`）。state は `state/<id>/<リポジトリ相対パスの slug>.snapshot`。
- SKILL.md の本文では `temp/` の差分フォルダを直書きせず、実行結果の `Diff folder` を見る形にした。動的コンテキストは常に `--list` を付けて呼ぶ（`allowed-tools` の `scripts/*.py *` に一致させるため）。
- 検証結果: `--list` で 2 対象、`claude-code`・`claude-cli` とも `--no-fetch` で「Semantic changes: no」（移した state が読まれていることも確認）。`claude plugin validate ./maintenance/plugin --strict` は既存の README の語数・install 行・icon の指摘で失敗するが、新スキルの読み込みは通っている（今回の変更とは無関係）。
