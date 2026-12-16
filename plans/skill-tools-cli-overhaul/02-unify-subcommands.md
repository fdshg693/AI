---
type: Plan Step
status: implementing-done
---

# Step 2: サブコマンドの統一と CLI モジュールの再編

> [00-overview.md](00-overview.md) の「コマンド体系の規則」「旧 → 新の対応表」が仕様。[01-split-large-modules.md](01-split-large-modules.md) の完了後に着手する（import 文と、01 で分けたモジュール内の文言を触るため）。

## やること

- 対応表どおりにパーサーを作り直す。旧コマンド名のエイリアス・非推奨警告・旧フラグの受け付けは一切残さない（旧名は argparse の「invalid choice」でそのまま失敗してよい）。トップレベルの `COMMAND_GROUPS`・`_GroupedCommandsHelpFormatter`・トップレベルの description/epilog（`cli/__init__.py`）も新体系で作り直す。
- `cli/` をグループ単位のモジュールに再編する。`cli/skills.py`（1359 行）は動詞ごと（list・install / installed・remove / sync / update / adopt・unmanaged）に分け、`cli/__init__.py` は「パーサー組み立て + ディスパッチ + 例外→終了コード + セッションログ」だけにする。パーサー構築は既に公開されている `build_parser(prog=...)` をそのまま使う。
- `--fb` トップレベルフラグの前処理（`cli/fb_cmd.py` の `fb_requested`/`execute_fb`）を消し、`feedback add` の通常のサブパーサーにする。`--fb-kind`/`--fb-text`/`--fb-title` は `--kind`/`--text`/`--title` に。stdin からの本文読み取りと、catalog 選択オプション（`--config`・`--source`・`--repo`・`--github-*`）は維持する。使われていない `compat_search` 引数（`cli/__init__.py`）など、旧体系の互換の残りも同時に消す。
- **セッションログのマスク処理を追従させる**: `cli/__init__.py` の `_REDACTED_FB_OPTIONS`（`--fb-text`・`--fb-title`・`--note`）と、`raw[0] == "search"`・`raw[0] == "fb" and raw[1] == "list"` の判定を、`feedback add --text/--title`・`feedback resolve --note`・`index search`・`feedback list` に合わせる。新名で本文・検索語がログに残らないことをテストで確かめる（`tests/test_runlog.py` も新名へ）。
- **`MUTATING_COMMANDS`（`cli/lock_cmd.py`）を追従させる**: `lockfile: true` の自動書き直しの判定は `(args.command, args.hooks_command)` を見ている。`skills` グループのサブコマンドの dest を判定に加え、`skills install/update/sync/remove/adopt` と `hooks install/update/sync/remove` で自動書き直しが走ることをテストで確かめる。
- コマンド名を文言に持つモジュールを新名にする: `install/lockfile.py`（`_HEADER` ほか）・`install/scope.py`・`install/unmanaged.py`・`index/build.py`・`hooks/install.py`・`feedback/__init__.py`・`projects/report.py`・`cli/lock_cmd.py`・`cli/__init__.py`。
- 共通オプションの監査: 全グループで `--global`・`--project-dir`・`--dry-run`・`--json`・`--all-projects`・`--config`/`--source` 系の名前・意味・metavar が揃っているかを確認し、ずれは揃える（親パーサー `cli/arguments.py` に寄せる）。
- `tests/test_cli.py`（1353 行）を新しいグループ単位のテストファイルに分け、全テストのコマンド呼び出しを新名へ書き換える。
- skill-tools 内の文書の旧コマンド名を新名にする: `README.md`・`docs/configuration.md`・`projects.md`・`lockfile.md`・`safety.md`・`link-mode-and-store.md`・`hooks.md`・`index-and-search.md`・`bundle-policy.md`・`skill-tools.yaml.example`（コメント）。`docs/commands.md` は Step3 で消すので直さない。
- `pyproject.toml` を最初のコミット（TODO (a)）で `0.18.0` に手で上げ、CHANGELOG の 0.18.0 に「破壊的変更」として対応表と lock ヘッダーの変更を載せる。

## 読むべきファイル・実行推奨Grep

**現在のパーサー構造を把握するため（優先度: 高）**

- 読む: `skill_tools/cli/__init__.py` 全体 — `COMMAND_GROUPS`・`build_parser`・`_fleet_selectors`（`--all-projects`。プロセス内で handler を呼ぶ）・`--fb` 前処理・セッションログのマスク・終了コード
- 読む: `cli/arguments.py`（共通オプション）、`cli/fb_cmd.py`・`cli/fb_records_cmd.py`、`cli/lock_cmd.py`（`MUTATING_COMMANDS`）
- 読む: `cli/skills.py` — 動詞ごとの境界と、`--all-projects` 用に外へ出している関数（`managed_skill_selectors`・`command_unmanaged_all_projects` 等）
- Grep: `add_parser\(|set_defaults\(|dest=` in `skill_tools/cli` — 全サブコマンドとハンドラー・dest の対応

**コマンド名・フラグ名が文字列として埋まっている箇所を拾うため（優先度: 高）**

- Grep: `list-skills|install-skills|installed-skills|update-skills|sync-skills|remove-skills|list-tools|install-tools|build-index|--fb|"fb"|"search"|"report"|"workflow"|skill-tools (adopt|search|report|workflow|fb)` in `skill_tools/` と `tests/`
- Grep: `"adopt"` — イベントの操作種別（`projects/events.py` の `OPERATIONS`）にも同じ語があるので、そちらは置換しない

## 触るファイル

### 新規

- `skill_tools/cli/` のグループ別モジュール（例: `skills_*.py`・`workflows_cmd.py`・`feedback_cmd.py`。既存の `*_cmd.py` の命名に揃える）
- `tests/` のグループ別テストファイル（`test_cli.py` を置き換え）

### 変更

- `skill_tools/cli/__init__.py`・`arguments.py`・`hooks.py`・`tools_cmd.py`・`index_cmd.py`・`workflow.py`・`report_cmd.py`・`projects_cmd.py`・`fb_records_cmd.py`・`lock_cmd.py`・`status_cmd.py`
- `skill_tools/install/lockfile.py`・`install/scope.py`・`install/unmanaged.py`・`index/build.py`・`hooks/install.py`・`feedback/__init__.py`・`projects/report.py`
- 既存テスト（`test_all_projects.py`・`test_fb.py`・`test_runlog.py`・`test_lockfile.py`・`test_skills_sync.py` 等、CLI やコマンド名を扱うもの）
- `tools/skill-tools/pyproject.toml`・`CHANGELOG.md`・`README.md`・`docs/*.md`（commands.md 以外）・`skill-tools.yaml.example`

### 削除

- `skill_tools/cli/skills.py`・`cli/fb_cmd.py`・`tests/test_cli.py`（分割先へ移したあと）

## 決定事項・注意点／落とし穴

- **グループの dest は `<group>_command`**（`skills_command`・`tools_command` 等。既存の `hooks_command` に合わせる）。`dest="skills"` にすると、`_fleet_selectors` が見ている位置引数の `args.skills`（list かどうかで判定）と衝突して `--all-projects` が壊れる。
- **黙って壊れる 2 か所**（マスク処理・`MUTATING_COMMANDS`）は、改名してもテストが落ちない。上の「やること」のテストを先に書いてから改名する。
- **lock ヘッダーの変更は受け入れる**（00-overview の決定）。`lockfile.py` は全文が一致するかで書き直しを決めるため、既存プロジェクトの `skill-tools.lock` はヘッダーだけの差分で書き換わる。`installed-skills --check-lock` 等の検査がヘッダー違いを drift と誤判定しないかはテストで確かめる。
- `events.jsonl` はコマンド名ではなく操作種別（`OPERATIONS`）を記録しているので、集計への影響は無い。
- `search` は単独で頻用されるが、規則を優先して `index search` にする（例外を作らない）。
- アンブレラの `justfile` は `hooks sync` だけを使っており影響しない。他の呼び出し元の更新は Step5。Step2〜5 の間はアンブレラ側の文書が旧名のままなので、間を空けない。
- 開発環境の `skill-tools` は `uv tool install --editable` なので、コミット前から新名で動く。手元のスクリプトやエイリアスで旧名を使っていれば壊れる（ユーザーに知らせる）。

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`: 「新しいサブコマンドは名詞グループ + 動詞の規則に従う（トップレベルの単独動詞は横断操作だけ）。規則はトップレベル `--help` の description にある」を 1 行足す。規則の本文はトップレベル `--help` の description に書く。

## 進め方

- メインのエージェントが実行する。TODO は次の 6 つで、各 TODO の終わりにテストを緑にしてコミットする。
  - (a) 版を 0.18.0 にし、パーサーの骨組み（`COMMAND_GROUPS`・dest 規約）と `cli/__init__.py` を整理する。マスク処理と `MUTATING_COMMANDS` のテストを先に置く
  - (b) skills グループ
  - (c) tools・index・workflows
  - (d) projects report・feedback
  - (e) 共通オプションの監査と、文言を持つモジュール（lockfile 等）
  - (f) CHANGELOG・README・docs・yaml.example

## 計画との差分

- TODO (a)〜(f) の 6 コミットを、tools サブモジュールの 2 コミット（コード+テスト+CHANGELOG・版／docs）にまとめた。骨組み（`command_key` での表引き）と各グループの改名が同じ `cli/__init__.py` の表に乗るため、途中の状態を緑に保つための一時コードが要らない形を選んだ。
- `tests/test_cli.py` は消さず、トップレベル（help・`--version`・旧名の拒否・CWD 非依存）だけを残した。他は `test_cli_skills.py`・`test_cli_index.py`・`test_cli_config.py`・`test_cli_tools.py`・`test_cli_workflows.py`・`test_cli_hooks_list.py` へ。
- 共通オプションの監査では名前・dest・metavar のずれは無く、変更なし。`hooks installed` に `--all-projects` が無い（`skills installed` にはある）のは機能差なので本プランでは扱わない。
- `--help` のグループ見出しを「install & manage」「browse the source」「state & setup」「feedback」に変えた。詳細は [progress/02-unify-notes.md](progress/02-unify-notes.md)。
