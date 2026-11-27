---
type: Plan Step
status: implementing-done
---

# Step 2: 変更系コマンドの `--all-projects`

## やること

`update-skills` / `sync-skills` / `hooks update` / `hooks sync` に `--all-projects` を足し、台帳の全スコープ（`global` を含む）へ順に実行する。

- 各スコープはそれぞれのルートの設定を読み、Step1 の `fleet.py` で source を識別子ごとに使い回す。Step1 で次ができている:
  - `projects/fleet.py` の `ledger_scopes()`（台帳 → `FleetScope(entry, scope, status)`。プロジェクトのパス順、global が最後。ディレクトリが無い `missing`・manifest が無い `no-manifest` は `scope=None` / そのまま返す）と `SourceCache`（`source(config)` / `catalog(config, kind, read)`。失敗した source も覚えて同じ例外を投げ直す）。
  - `cli/arguments.py` の `_add_scope_arguments(..., all_projects=True)` が `--all-projects` を `--project-dir` / `--global` と排他に足す。`resolve_scope` は `all_projects` を受けると `ConfigError` にする（台帳から解決するため）。
  - 全体への上書きの拒否 `_refuse_global_overrides` と、例外 → 終了コードの `_error_code` は `cli/status_cmd.py` にある。Step2 ではこれらを共通の場所（`fleet.py` か `cli/__init__.py` の `_exit_code`）へ移して status と共用する。
- スコープごとに見出し（`== C:/src/foo ==`）を出してから、既存のコマンドと同じ出力を出す。最後に「成功 n・失敗 m・飛ばした k」の集計を出す。
- 1 つのスコープが失敗（drift・source 不一致・ロック中など）しても残りを続け、1 つでも失敗があれば、失敗したスコープの終了コードのうち最大の値を返す（`4` > `3` > `2` > `1`。数値の大小で決め、重さの解釈を持ち込まない）。
- 各コマンドが持っているオプション（`--dry-run`・`--force`、sync 系の `--overwrite`）は全スコープに同じ意味で効く（`update-skills` には `--overwrite` は無い）。`--force` と `--all-projects` の併用は、`--dry-run` で確認するよう stderr に注意を出す。
- 選択子（スキル名）を渡したときは、そのスキルを管理しているスコープだけが対象になる。

## 読むべきファイル・実行推奨Grep

**既存の 1 スコープの処理の呼び方を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_update` / `_command_sync` — 引数 `scope` を受け取る形か、内部で `resolve_scope` しているか。スコープを外から渡せる形にする
- 読む: `tools/skill-tools/skill_tools/cli/hooks.py` の update / sync
- 読む: `tools/skill-tools/skill_tools/cli/__init__.py` — 例外から終了コードへの変換（スコープごとに変換して続けるため）

**ストアとの関係を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/install/store.py` の `ensure` / ストアの更新 — リンク方式の entry を持つスコープが複数あるとき、ストアの更新が 1 回で済むか

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/projects/fleet.py` — スコープを順に回し、結果を集計する
- `tools/skill-tools/skill_tools/cli/skills.py` — update / sync を外から渡したスコープと source で動かせるようにする
- `tools/skill-tools/skill_tools/cli/hooks.py` — 同上
- `tools/skill-tools/skill_tools/cli/__init__.py` — 例外の変換をスコープ単位で使える関数にする
- `tools/skill-tools/tests/test_skills_sync.py` / `test_hooks_sync.py`
- `tools/skill-tools/docs/projects.md` / `docs/commands.md`

### 新規

- `tools/skill-tools/tests/test_all_projects.py` — 複数の一時プロジェクトを台帳に登録し、失敗の継続と終了コードを確かめる

## 決定事項・注意点／落とし穴

| 決定                                                                      | 理由                                                                                      |
| ------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| 対象の順は台帳の登録順ではなくパスの辞書順、`global` は最後               | 出力を毎回同じにする。global を最後にするのは、プロジェクトで止まった問題を先に見せるため |
| `--all-projects` は `--project-dir` / `--global` と排他（終了コード `2`） | 対象の指定が二重になる                                                                    |
| ホーム（とその祖先）が台帳にあってもプロジェクトとしては処理しない        | 既存の `ensure_project_root_allowed` の規約                                               |

- 落とし穴: プロジェクトごとの設定で source が違うと、使い回す source が複数になる。識別子でまとめ、プロジェクトの設定に `--source` などの上書きを全体へ渡さない（全体に渡すと暗黙の source 切り替えになる）。
- 落とし穴: `sync-skills --all-projects` は `install_skills` が空のスコープでエラー（既存の挙動）になる。全スコープ操作では「`install_skills` が無いので飛ばした」として数え、失敗にはしない。
- 落とし穴: `store update` を全スコープのたびに呼ばない。リンク方式の entry は 1 回のストア更新で全プロジェクトに効く。

## ルール更新ポイント

- `tools/skill-tools/docs/projects.md`: 全スコープ操作の対象・順序・失敗時の継続・終了コード・`--force` の注意。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「スコープを外から渡せる形への整理（挙動不変）」「skills の `--all-projects`」「hooks の `--all-projects`」の 3 項目。
