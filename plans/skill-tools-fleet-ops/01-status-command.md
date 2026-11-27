---
type: Plan Step
status: implementing-done
---

# Step 1: `status` コマンド

## やること

`skill-tools status [--project-dir P | --global | --all-projects] [--json] [--offline]` を足す。管理下の entry ごとに次の状態を出し、何も変更しない。

- スキル: `up-to-date` / `outdated`（版 a → b、版が同じなら `content changed`）/ `drifted`（配置先のファイルが manifest と違う）/ `missing`（配置先が無い）/ `not-in-catalog` / `source-mismatch`（設定の source と記録の source が違う）。
- フック: 同じ分類（登録ファイルのエントリの hash も確認する）。
- `--offline` は source を読まず、drift と missing だけを確認する（ネットワーク不要）。
- 終了コード: 一覧を出せれば、更新できるもの・drift があっても `0`。`--exit-code` を付けたときだけ、要対応の entry があれば `5` を返す（既存の `0`〜`4` と重ねない。`1` は分類されない異常で使われている）。設定・source の異常は既存の `2` / `3`。`docs/safety.md` の終了コード表に `5` を足す。

## 読むべきファイル・実行推奨Grep

**判定ロジックを再利用するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_command_update` / `_unchanged` と `cli/arguments.py` の `_entry_matches_source` — 更新の要否と source の一致の判定。status は同じ関数を「適用せずに」呼ぶ
- 読む: `tools/skill-tools/skill_tools/cli/skills.py` の `_managed_entries` — lock を取って `recover_transaction` を呼ぶので、status からは使わない（manifest を直接読む）
- 読む: `tools/skill-tools/skill_tools/install/manifest.py` の `verify_entry` / `verify_link_entry` — drift の判定（例外で返す形なので、status では例外を状態に変換する）
- 読む: `tools/skill-tools/skill_tools/cli/hooks.py` の update の判定

**全スコープの扱いを決めるため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/projects/ledger.py`（台帳プランの Step1 で作る）
- 読む: `tools/skill-tools/skill_tools/install/scope.py` の `resolve_scope` — `--all-projects` を `--project-dir` / `--global` と排他にする

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/cli/status_cmd.py` — `status` コマンド
- `tools/skill-tools/skill_tools/projects/fleet.py` — 台帳のスコープを列挙し、source を識別子ごとに使い回す共通処理（Step2 でも使う）
- `tools/skill-tools/tests/test_status_cmd.py`

### 変更

- `tools/skill-tools/skill_tools/cli/skills.py` — 判定部分を status から呼べる関数に切り出す（挙動は変えない）
- `tools/skill-tools/skill_tools/cli/hooks.py` — 同上
- `tools/skill-tools/skill_tools/cli/arguments.py` — `--all-projects` の共通定義
- `tools/skill-tools/skill_tools/cli/__init__.py` — `status` の登録
- `tools/skill-tools/docs/commands.md` / `docs/safety.md`（終了コード `5`）/ `README.md`
- `tools/skill-tools/pyproject.toml` — 版を上げる（minor。fleet-ops で 1 回）
- `maintenance/docs/skill-tools-contract.md`

## 決定事項・注意点／落とし穴

| 決定                                                                                                           | 理由                                                       |
| -------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| status は journal の復旧も lock の取得もしない。中断した transaction があるスコープは `interrupted` と出すだけ | 読むだけのコマンドで他プロジェクトのファイルを書き換えない |
| 判定を切り出すときは、既存の update のテストが変更なしで通ることを確認してから status を足す                   | 切り出しで update の挙動が変わるのを防ぐ                   |
| `--all-projects` で台帳に `missing` のスコープがあれば、その行を出して続ける                                   | 台帳の掃除は `projects prune` の役目                       |

- 落とし穴: `verify_entry` は drift を例外で返し、メッセージにファイル一覧を含める。status の JSON では例外文字列でなく、変更・欠落のファイル一覧を構造化して出す。
- 落とし穴: リンク方式の entry はストアの entry の状態が判定の正本（ストアの drift はストアの manifest の hash で見る）。同じストアの entry を複数のプロジェクトが指すので、全スコープ表示ではストアの判定を 1 回にまとめる。

## 計画との差分

詳細は [progress/01-implementation-notes.md](progress/01-implementation-notes.md)。

- 判定の切り出しは `cli/skills.py` / `cli/hooks.py` ではなく下の層に置いた: `install/manifest.py` の `copy_entry_drift`（`verify_entry` が使う）と `hooks/install.py` の `expected_hook_entry`（`_Planner.install` と登録の組み立てを共有）。スキルの「更新が要るか」は既存の `bundle_file_hashes` の比較をそのまま使う。
- `--offline` で問題の無い entry は `intact`。スコープ単位の状態は `interrupted`（journal あり）・`missing`・`no-manifest`・`error`。ストアに journal があるリンクの entry も `interrupted`。
- `--all-projects` は Step2 の決定に合わせ、global を最後にし、`--config` / `--source` / `--repo` / `--github-*` を終了コード `2` で拒否する。`--all-projects` で異常のあったスコープは `error` 行で出して続け、最後に異常の最大の終了コードで終わる。
- `status` は台帳も更新しない（`installed-skills` は touch するが、`status` は全スコープを読むので書かない）。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md`: 目的別コマンドの表に `status` の行。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「判定の切り出し（挙動不変）」「status（1 スコープ）」「`--all-projects`・`--offline`・JSON」の 3 項目。
