---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] [01-upstream-copy-entries.md](01-upstream-copy-entries.md) — copy 方式のスキルを local source へ書き戻す `skills upstream`
- [x] [02-link-and-patch.md](02-link-and-patch.md) — link 方式（ストア）の書き戻しと、書き戻せない source 向けの `--patch`
- [x] [03-hook-source-map.md](03-hook-source-map.md) — フックの配布ファイル → 元のソースの対応表をビルドで出す（agent-tooling 側）
- [x] [04-hooks-upstream.md](04-hooks-upstream.md) — 配置先で直したフックを元のソースへ書き戻し、再ビルドで確かめる `hooks upstream`
- [x] [05-tools-direct-edit.md](05-tools-direct-edit.md) — ツールを source で直接直す流れ（`tools list --json` の `editable`、`tools reinstall`）
- [x] [06-docs-and-agent-guide.md](06-docs-and-agent-guide.md) — 文書と、エージェント向けの使い方（FB より先に直すことを検討させる）

# 別リポジトリで直したスキル・フック・ツールを元のソースへ反映する（`skill-tools ... upstream`）実装プラン - 概要

## 要件

- 他リポジトリに `skill-tools` で入れたスキル・フックを、その場（配置先）で直したら、1 コマンドで元の source（このマシンの AI リポジトリの clone）へ反映できるようにする。ツールは他リポジトリにコピーが無いので、他リポジトリから source を直接直して入れ直せるようにする。今の「`feedback add` して、AI リポジトリ側で直されるのを待つ」往復を、直せる場面では省く。
- 書き戻しは、インストール後に source 側も変わっていた場合に相手の変更を黙って上書きしない（3 者比較で衝突を検出して止める）。間違えた変更は source 側の git で戻せる前提で、編集そのものは制限しない。
- 書き戻した後、その配置先は「source と同じ」状態として管理下に残り、次の `skills update`／`hooks update` が drift で止まらない。
- source が GitHub のとき・機械的に書き戻せないときも、「何を変えたか」を差分として取り出せる。

## 実装ステップ

1. [01-upstream-copy-entries.md](01-upstream-copy-entries.md) — copy 方式（プロジェクト・`--global`）のスキルを、manifest の記録ハッシュを基準にした 3 者比較で local source へ書き戻す
2. [02-link-and-patch.md](02-link-and-patch.md) — link 方式のスキルの書き戻しと `--patch`
3. [03-hook-source-map.md](03-hook-source-map.md) — フックの配布ファイルは複数のソースをまとめたビルド成果物なので、行範囲 → 元ファイルの対応表と再ビルドのコマンドを `generated/sourcemap.json` に出す
4. [04-hooks-upstream.md](04-hooks-upstream.md) — 対応表で差分を元のソースへ戻し、再ビルドした配布ファイルが配置先と一致することで確かめる（Step 1・2・3 の後）
5. [05-tools-direct-edit.md](05-tools-direct-edit.md) — ツールは書き戻しではなく直接編集。editable かどうかの表示と、editable でないものの入れ直し
6. [06-docs-and-agent-guide.md](06-docs-and-agent-guide.md) — `docs/`・README と、`skill-tools-cli` スキルに「直せるなら直して反映、直せないときだけ feedback」の手順を書く

## 主要な決定事項

| 決定                                                                                                                                      | 理由                                                                                                                                                                                                     |
| ----------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 新しい動詞 `upstream` を `skills` と `hooks` に足す（名前の候補 `push`・`writeback`・`contribute` は採らない）                            | `push` は git の push と紛れ、`writeback` は廃止済みの旧 `~/C/settings` 書き戻しと紛れる。「上流（source）へ送る」が一語で伝わる                                                                         |
| 3 者比較の基準（base）は manifest に記録したインストール時の SHA-256                                                                      | スキルもフックも既に配置したファイルのハッシュを持っており、新しい記録を足さずに「配置先だけが変わった／source だけが変わった／両方が変わった」を区別できる                                              |
| source のファイルが base から変わっていて、配置先とも違うものは衝突として全体を止める（何も書かない）。`--force` で配置先の内容を優先する | 編集は git で戻せるが、他のエージェントの未コミットの変更を黙って上書きすると戻す元が無い（AGENTS.md の同時作業の前提）                                                                                  |
| 書き戻し先は manifest の `source` が local で、かつ今の設定の source と同じ clone のときだけ。違えば終了コード 3（source）                | 古い clone や別端末のパスへ書くのを防ぐ。GitHub source は手元に書く場所が無いので `--patch` に回す                                                                                                       |
| フックは配布ファイル（`generated/`）ではなく元のソース（`scenarios/` など）へ戻し、ビルドし直して配置先と一致するかで成否を決める         | `generated/` は次の `generate` で上書きされる。一致しないときは機械的な書き戻しを諦めて `--patch` で渡す                                                                                                 |
| フックの対応表は `catalog.json`・`repo-hooks.yaml` に入れず別ファイルにする                                                               | 両者は skill-tools が未知のキーで止まる厳格な検証をしており、キーを足すと古い skill-tools がフックを扱えなくなる                                                                                         |
| ツールには `upstream` を作らない。source を直接直し、editable でないものだけ入れ直す                                                      | ツールは他リポジトリにコピーされず、19/24 件は editable で直した時点で反映される                                                                                                                         |
| フックの登録エントリ（settings.json の手編集）と seed 設定は書き戻さない                                                                  | 登録はハッシュしか記録が無く、どの値をどう変えたか特定できない（`hook.yaml` を直すよう案内する）。seed は利用者が編集する前提の配置先固有の設定                                                          |
| スキルの `meta.version` は skill-tools が上げない。書き戻し後に「版を上げてから source 側でコミットする」案内を出す                       | `meta.version` の上げ方は AI リポジトリ固有の規約で、skill-tools は汎用 CLI                                                                                                                              |
| git の操作（コミット・ブランチ作成）はしない。書いたファイルの属する git リポジトリを出力し、2 段階コミットを案内する                     | コミットの単位・ブランチ・サブモジュールのポインタ更新は source 側の運用。戻すのも git で行える                                                                                                          |
| 案として「source の clone を直接指すリンク方式（dev link）」は採らない                                                                    | 既存の設計がリンク先をストアに限っている理由（バンドルポリシー・開発途中の変更を見せない）に反し、macOS では Claude Code が symlink のスキルを読まない報告もある。フックはビルドが挟まるので成り立たない |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照）

### 新規

- `tools/skill-tools/skill_tools/cli/skills_upstream.py`
- `tools/skill-tools/skill_tools/install/upstream.py`
- `tools/skill-tools/skill_tools/hooks/upstream.py`
- `tools/skill-tools/skill_tools/hooks/sourcemap.py`
- `tools/skill-tools/skill_tools/cli/hooks_upstream.py`
- `tools/skill-tools/tests/test_upstream.py`
- `tools/skill-tools/tests/test_hooks_upstream.py`
- `tools/skill-tools/docs/upstream.md`
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/sourcemap.json`（生成物）

### 変更

- `tools/skill-tools/skill_tools/cli/skills_cmd.py`・`tools/skill-tools/skill_tools/cli/hooks.py`・`tools/skill-tools/skill_tools/cli/tools_cmd.py`
- `tools/skill-tools/skill_tools/install/store.py`（Step 2）
- `tools/skill-tools/README.md`・`tools/skill-tools/docs/hooks.md`・`tools/skill-tools/docs/cli-reference.md`（生成）
- `tools/skill-tools/pyproject.toml`・`tools/skill-tools/CHANGELOG.md`（挙動を変えるコミットごとに版と見出し）
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/build/build.py` とそのテスト、`agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（`meta.version` を上げる）

## ルール更新ポイント

- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step 6, 既存に節を追加・既存の記述を改める）: 他リポジトリで不具合に気づいたときの判断順（スキル・フックは直して `upstream`、ツールは source を直接直して必要なら `tools reinstall`、それ以外は `feedback add`）と、別リポジトリを書き換えるのでユーザーの了承を取ってから行うこと
- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（Step 3, 1 項目）: `generated/sourcemap.json` は skill-tools が読む契約で、形を変えるなら `schemaVersion` を上げること

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 つの TODO にする。各ステップの実行主体・TODO 粒度は各ステップファイルの「進め方」節を見る。
- Step 3 は agent-compat、それ以外は `tools/` サブモジュールの中。各ステップのコミットはそのサブモジュールの中で行い、最後にアンブレラでポインタを更新する（`maintenance/plugin/skills/committing/SKILL.md`）。
- Step 4 は Step 1（共通部品）と Step 3（対応表）の完了後。Step 5 は独立していて、いつでも着手できる。

## 実行中に判明した変更

- Step 1: `upstream` は events に記録しないことにしたため、変更ファイル一覧から `projects/events.py` を外した（[01 の「実行中に判明した変更」](01-upstream-copy-entries.md#実行中に判明した変更)）
- Step 2: コピーの entry とストアの書き込みを別々のロックで行い、書く前に計画し直す。`--patch` は entry ごとに記録した source と比べる（[02 の「実行中に判明した変更」](02-link-and-patch.md#実行中に判明した変更)）
- Step 3: 区間の種類を増やし（import の印は `imports`）、整形で増減する空行を difflib で写す（[03 の「実行中に判明した変更」](03-hook-source-map.md#実行中に判明した変更)）
- Step 4: コマンド本体を `cli/hooks_upstream.py` に分け、区間をまたぐ同じ行数の置き換えは境目で分けて対応させる（[04 の「実行中に判明した変更」](04-hooks-upstream.md#実行中に判明した変更)）
- Step 5: `tools reinstall` に `--dry-run` を足し、`git status` はリポジトリのルートからツールのパスに絞って出す（[05 の「実行中に判明した変更」](05-tools-direct-edit.md#実行中に判明した変更)）
- Step 6: AGENTS.md の docs 一覧への追加と、スキルの link 方式の記述の書き分け（[06 の「実行中に判明した変更」](06-docs-and-agent-guide.md#実行中に判明した変更)）
