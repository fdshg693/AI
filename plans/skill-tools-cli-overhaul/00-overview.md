---
type: Plan
status: implementing-in-progress
order: 1/2
blocks:
  - ../skill-tools-telemetry/00-overview.md # 本プランの全ステップ完了後に着手。telemetry の Step4・Step5 は新しいコマンド名（`feedback add` 等）と docs/commands.md 廃止を前提に書き直す
---

## 実装ステータス

- [x] [01-split-large-modules.md](01-split-large-modules.md) — 600 行超えの非 CLI モジュールとテストを、挙動を変えずに分割
- [x] [02-unify-subcommands.md](02-unify-subcommands.md) — サブコマンドを「名詞グループ + 動詞」に統一（破壊的変更）し、CLI モジュールをグループ単位に再編
- [x] [03-help-as-ssot.md](03-help-as-ssot.md) — `--help` に説明・例を移し、ヘルプページ生成器を作り、docs/commands.md を削除
- [ ] [04-precommit-help-build.md](04-precommit-help-build.md) — skill-tools の版が上がったコミットでヘルプページを再生成・ステージする pre-commit タスク
- [ ] [05-update-external-references.md](05-update-external-references.md) — アンブレラ・スキル・他プランにある旧コマンド名と commands.md への参照を更新

# skill-tools の CLI 整理（分割リファクタ・サブコマンド統一・--help SSOT 化）実装プラン - 概要

## 要件

元の依頼:

> tools/skill-toolsの改善をしたい
>
> - ちらほら見られる６００行超えのような単一ファイルのリファクタ
> - サブコマンドが不揃いで見にくいのでこの機会に意味が通る形に統一（後方互換性は完全無視で破壊的変更でよい。無駄な後方互換用のコードなどを残して汚さない）
> - tools/skill-tools/docs/commands.mdが無駄に詳細でたんなる２重管理。このファイルは消して全ての内容は--helpをSSOTにする
> - そのうえで、pre-commitでskill-toolのバージョン更新にともないヘルプページを自動ビルドしてコミットするようにする

- 600 行を超える単一ファイル（本体・テスト）を、責務ごとのモジュールに分ける。挙動は変えない。
- サブコマンドを一貫した規則に揃える。旧名のエイリアス・非推奨警告・移行用コードは一切残さない。
- コマンドごとの挙動・例の正本を argparse の `--help` にし、`docs/commands.md` を削除する。概念を説明する他の docs（configuration / hooks / safety / lockfile 等）は残す。
- `--help` 全体を 1 枚の Markdown（生成物）にまとめ、skill-tools の版が上がるコミットで pre-commit が自動で作り直してコミットに含める。

## 実装ステップ

1. [01-split-large-modules.md](01-split-large-modules.md) — `install/installer.py`・`config/__init__.py`・`install/store.py`・`install/manifest.py` と 600 行超えのテストを分割（挙動不変、テストはそのまま緑）
2. [02-unify-subcommands.md](02-unify-subcommands.md) — 下の対応表どおりにコマンド体系を作り直し、`cli/skills.py`（1359 行）・`cli/__init__.py`・`tests/test_cli.py` をグループ単位に分割
3. [03-help-as-ssot.md](03-help-as-ssot.md) — commands.md の内容を各パーサーの `description`/`epilog` に移し、`docs/cli-reference.md` の生成器を作って初回生成、commands.md を削除し skill-tools 内のリンクを張り替え
4. [04-precommit-help-build.md](04-precommit-help-build.md) — `maintenance/scripts/precommit` に生成タスクを足す（`tool-version-bump` の後に走る）
5. [05-update-external-references.md](05-update-external-references.md) — `skill-tools-cli` スキル・README・maintenance docs・他プランなどの旧コマンド名を一括更新

01 → 02 → 03 は順に依存する（02 は 01 で分けたモジュールの中の文字列・import も触るので、01 をコミットしきってから着手）。04 と 05 はどちらも 03 の完了が前提で、互いには独立。

## 主要な決定事項

### コマンド体系の規則

- 原則は `skill-tools <名詞グループ> <動詞>`。数えられるリソースは複数形（`skills`・`hooks`・`tools`・`workflows`・`projects`）、不可算・単一物は単数（`config`・`store`・`index`・`feedback`）。
- トップレベルの単独動詞は、複数のリソースにまたがる操作だけに許す: `status`（スキル+フック）、`lock`（スキル+フック）、`self-update`（CLI 自身）。
- 同じ意味の動詞は全グループで同じ語を使う: `list`（カタログ側）/`installed`（管理下）/`install`/`update`/`sync`/`remove`。`skills` と `hooks` は同じ動詞セットになる。
- 共通オプション名（`--global`・`--project-dir`・`--dry-run`・`--json`・`--all-projects`・`--config`・`--source` 系）はグループ間で揃っているかを 02 で監査し、ずれていれば揃える。設定ファイルのキー（`install_skills`・`hooks.install` 等）は CLI ではないので本プランでは変えない。

### 旧 → 新の対応表

| 旧                                                                       | 新                                                                      |
| ------------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| `list-skills`                                                            | `skills list`                                                           |
| `install-skills`（`install-skills self`）                                | `skills install`（`skills install self`）                               |
| `installed-skills`（`--unmanaged`）                                      | `skills installed`（`--unmanaged`）                                     |
| `update-skills` / `sync-skills` / `remove-skills`                        | `skills update` / `skills sync` / `skills remove`                       |
| `adopt`                                                                  | `skills adopt`                                                          |
| `store list/update/gc`                                                   | 変更なし                                                                |
| `workflow list/show`                                                     | `workflows list/show`                                                   |
| `hooks list/install/installed/update/sync/remove`                        | 変更なし                                                                |
| `list-tools` / `install-tools`                                           | `tools list` / `tools install`                                          |
| `build-index` / `search`                                                 | `index build` / `index search`                                          |
| `report`                                                                 | `projects report`（台帳とイベントの集計なので `projects` に入れる）     |
| `projects list/scan/prune/forget`                                        | 変更なし                                                                |
| `config show/explain/init`                                               | 変更なし                                                                |
| `status` / `lock` / `self-update`                                        | 変更なし                                                                |
| `--fb NAME [--fb-kind] [--fb-text] [--fb-title]`（トップレベルのフラグ） | `feedback add NAME [--kind] [--text] [--title]`（stdin 読み取りは維持） |
| `fb list` / `fb resolve`                                                 | `feedback list` / `feedback resolve`                                    |

- `--fb` のトップレベルフラグは argparse の外で前処理している（`cli/fb_cmd.py` の `fb_requested`）。`feedback add` に移すことでこの特別扱いを丸ごと消す。
- 版は破壊的変更なので `0.17.x` → `0.18.0`（1.0 未満なのでマイナー）。Step2 の最初のコミットで上げ、CHANGELOG に対応表を載せる。
- `skill-tools.lock` のヘッダーにはコマンド名が書かれている（`install/lockfile.py` の `_HEADER`）。新名に変えると、既存プロジェクトのコミット済み lock ファイルは次の書き込みでヘッダーだけ書き換わる。これは受け入れ、CHANGELOG に明記する（読み取り側の互換処理は入れない）。

### ヘルプページ

- 生成物は `tools/skill-tools/docs/cli-reference.md`（手編集禁止の注記と生成元の版を先頭に書く）。トップレベルと全サブコマンドの `format_help()` を、コマンドごとの見出し + コードブロックで並べる。
- 生成器は skill-tools 側（`skill_tools/cli/help_doc.py`）に置き、既に公開されている `build_parser(prog=...)` を使う。pre-commit 側（`maintenance/scripts`）は版の変化の判定と `git add` だけを持つ薄いタスクにする。skill-tools はアンブレラの uv workspace のメンバーなので、pre-commit の環境から直接 import できる。

## 変更/新規ファイル一覧

- `tools/skill-tools/skill_tools/install/`・`config/` — 01 で分割（新規モジュール数個）
- `tools/skill-tools/skill_tools/cli/` — 02 でグループ単位に再編（`skills_*`・`tools_cmd`・`index_cmd`・`feedback_cmd` 等。セッションログのマスク処理・`MUTATING_COMMANDS` の追従を含む）、03 で `description`/`epilog` を追記、`help_doc.py` 新規
- `tools/skill-tools/skill_tools/` のコマンド名を文言に持つモジュール（`install/lockfile.py`・`install/scope.py`・`install/unmanaged.py`・`index/build.py`・`hooks/install.py`・`feedback/__init__.py`・`projects/report.py`） — 02
- `tools/skill-tools/tests/` — 01・02 で分割・改名追従（`test_runlog.py` を含む）、03 で生成器のテスト
- `tools/skill-tools/docs/*.md`・`skill-tools.yaml.example` の本文の旧コマンド名 — 02
- `tools/skill-tools/docs/commands.md` — 03 で削除
- `tools/skill-tools/docs/cli-reference.md` — 03 で新規（生成物）
- `tools/skill-tools/README.md`・`AGENTS.md`・`CHANGELOG.md`・`pyproject.toml` — 02・03
- `.prettierignore` — 03（生成物を初めてコミットする前に整形対象から外す）
- `maintenance/scripts/precommit/__main__.py`（preflight を含む）・`maintenance/scripts/release/`・`check/`（新規モジュール）・`maintenance/scripts/tests/`・`maintenance/scripts/AGENTS.md` — 04
- `tools/_plugin/my-tools/skills/skill-tools-cli/`・`README.md`（アンブレラ）・`maintenance/docs/*`・`maintenance/plugin/*`・`docs/integrations/*` ほか — 05

## ルール更新ポイント

- `tools/skill-tools/AGENTS.md`（03）: 「コマンドごとの挙動 → docs/commands.md」を「`--help` が正本。挙動を変えたらパーサーの `help`/`description`/`epilog` を同じ変更で直す。`docs/cli-reference.md` は生成物で手編集しない」に置き換える。
- `maintenance/docs/tool-conventions.md`（04）: 「CLI のヘルプページは生成物として pre-commit が作る」仕組みを、skill-tools の例として 1 段落足す（他ツールへ広げるかは書かない）。
- `maintenance/scripts/AGENTS.md`・`precommit/__main__.py` の docstring（04）: 新しい `release/`・`check/` モジュールとタスクの説明を足す。
- `maintenance/docs/tool-companion-skills.md`（05）: FB の保存コマンドを `skill-tools feedback add` に改める。

## 進め方

- メインのエージェントが順に実行する。05 の参照洗い出しだけは Explore サブエージェントに委任してよい（置換の採否はメインが判断）。
- TODO はステップ単位、ただし 02 は「グループごと（skills / tools・index・workflows / projects・feedback）」に 1 TODO = 1 コミットへ分ける。
- 04 は `plans/precommit-followups`（status `ready`）と同じ `precommit/__main__.py` の preflight・`--all` を触る。形式上の依存は宣言しないが、04 着手時に相手の進み具合を確認し、相手が実行中ならその変更の上に載せる。
- サブモジュール `tools/` の中でコミットしてから、アンブレラでポインタを更新する（2 段階）。04 はアンブレラ本体のコミット。
