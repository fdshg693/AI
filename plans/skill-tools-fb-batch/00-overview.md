---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-research-copilot-cli-tools.md](01-research-copilot-cli-tools.md) — Copilot CLI のモデル系統ごとのツール名・フォルダ作成手段の調査
- [x] [02-config-per-workflow.md](02-config-per-workflow.md) — 起動するワークフローの設定だけを必須にする + cline の例のモデル ID 差し替え
- [x] [03-copilot-cli-tools.md](03-copilot-cli-tools.md) — copilot_cli コアの編集ツール・フォルダ作成の修正
- [x] [04-core-extra-preflight.md](04-core-extra-preflight.md) — 設定のコアが使う extra の欠落を起動時に知らせる
- [ ] [05-final-verify-fix.md](05-final-verify-fix.md) — 最後の検証が失敗したら直すだけの反復を 1 回足す
- [ ] [06-wrapup.md](06-wrapup.md) — 同伴スキル・文書の更新と FB の削除

# tools/skill-tools/fb にたまった FB の一括対応 - 概要

## 要件

- `tools/skill-tools/fb/`（gitignore 済み）にある FB 7 件すべてに対応し、完了時に FB ファイルを消す。
- 6 件は `workflow/agentflow`（0.2.4 時点の FB。現在 0.2.5）。残る 1 件 `fb/skills/alpha/20260913-123456-fb.md` は skill-tools のテストの残骸（本文 `default`、`plugins/one/...` は tests の架空リポジトリ）。2026-12-16 09:12 の config 分割リファクタ途中に一度だけ書かれたもので、現在のテスト全体（721 件）を流しても再生成されないことを確認済み。削除だけで、コード変更はしない。

| FB（`fb/tools/agentflow/`） | 内容                                                                                               | 対応ステップ |
| --------------------------- | -------------------------------------------------------------------------------------------------- | ------------ |
| `20261215-155230`           | 使わない `todo_detail_runner` のテーブルまで必須で `--help` も失敗                                 | 02           |
| `20261215-161442`           | 例の `cline-pass/minimax-m3` が `model not found`                                                  | 02           |
| `20261215-165348`           | copilot_cli + GPT 系モデルに編集ツールが渡らない                                                   | 01 → 03      |
| `20261215-165353`           | copilot_cli のエージェントが新しいフォルダを作れず stagnant                                        | 01 → 03      |
| （Step1 で発見）            | copilot_cli の `grep` で保護ファイル（`.env` など）の中身が読める                                  | 03           |
| `20261215-172410`           | `skill-tools tools install agentflow` で extra が `[claude]` に戻り codex コアが黙って使えなくなる | 04           |
| `20261215-172415`           | 最後の反復で検証が失敗しても直す反復が無く all_done で終わる                                       | 05           |

## 実装ステップ

1. [01-research-copilot-cli-tools.md](01-research-copilot-cli-tools.md) — Copilot CLI 1.0.125 の実機・文書でツール名とフォルダ作成手段を確かめる（調査）
2. [02-config-per-workflow.md](02-config-per-workflow.md) — `load_config` を起動ワークフロー単位の検証にする。cline の例の ID を差し替える
3. [03-copilot-cli-tools.md](03-copilot-cli-tools.md) — Step1 の結果で `READ_TOOLS`/`WRITE_TOOLS` とフォルダ作成を直す
4. [04-core-extra-preflight.md](04-core-extra-preflight.md) — 起動時に SDK コアの import 可否を検査し、再インストールのコマンドを出す
5. [05-final-verify-fix.md](05-final-verify-fix.md) — `run_loop` に最終検証の修正反復を足す
6. [06-wrapup.md](06-wrapup.md) — 同伴スキル `agentflow-cli`・AGENTS.md の更新、FB 削除

順序は 02 → 04 で固定（どちらも各ワークフローの main の `load_config_or_exit` の直後を触るので、02 で作る起動時検査の置き場所を 04 が使う）。03 は 01 の後。03 と 05 はどちらも todo 系のプロンプトを触るので並行させない。06 は最後。

## 主要な決定事項

| 決定                                                                                                               | 理由                                                                                                                                                                                                                                                                                      |
| ------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| FB の extra 問題は agentflow 側の起動時検査で直し、`registry/repo-tools.yaml` の install と skill-tools は変えない | `requires_install` はカンマ区切りで extra を 1 つしか書けない（`repo-tools.yaml` のコメント）。uv の receipt から既存 extras を拾って保つのは skill-tools に uv 固有の知識を持ち込む。FB の「せめて」の期待（起動時に再インストールのコマンド付きで知らせる）を満たし、どの入れ方でも効く |
| 最終検証の修正反復は `--fix-final-verify` を付けたときだけ有効（`--require-verify` と組み合わせ可）                | `--require-verify` の既定を変えると、エージェント呼び出しが増える破壊的変更になり、既存の契約テスト（`test_require_verify_when_all_done_at_start`）も壊れる。opt-in にして既存の動作を保つ                                                                                                |
| 修正反復は `max_iterations` の範囲内で 1 回だけ                                                                    | FB の期待どおり。直らなければ現状と同じ終わり方（警告 / `--require-verify` なら 1）                                                                                                                                                                                                       |
| copilot_cli は両系統のツール名を並べ（`apply_patch` 追加）、`grep` を外し、シェルは見せない                        | Step1 で実機確認: 知らないツール名は無視される。ディレクトリ全体の検索で保護ファイルが読める既存の不具合がある。シェルは `read` / `write` の拒否をすり抜ける（詳細は Step3）                                                                                                              |
| alpha の FB はコード変更なしで削除                                                                                 | 現在のテストでは再現しない（概要の要件参照）                                                                                                                                                                                                                                              |

## 変更/新規ファイル一覧

（各ファイルの役割・読むべき既存ファイルは各ステップを参照。パスはすべて `workflow/agentflow/` 基準、サブモジュール `workflow/` の中）

### 変更

- `src/agentflow/common/config.py`、`src/agentflow/common/test_config.py`
- `src/agentflow/common/cli.py`、`workflows/{minimal_agent,todo_runner,todo_detail_runner}/` の main（起動時検査の呼び出し）
- `config.example.toml`、`AGENTS.md`
- `src/agentflow/cores/copilot_cli/core.py`、`test_copilot_cli_core.py`、`AGENTS.md`
- `src/agentflow/common/interface.py`、SDK コア（claude / codex / copilot / cursor）の `core.py`、`cores/test_core_contract.py`
- `src/agentflow/common/loop.py`、`test_loop.py`、`common/run_record.py`、`runs.py`、`workflows/test_contract.py`、`workflows/todo_runner/todo_runner.py`、`workflows/todo_detail_runner/todo_detail_runner.py`、`workflows/todo_detail_runner/prompts.py`
- `workflow/_plugin/workflow-tools/skills/agentflow-cli/SKILL.md`（`meta.version` を上げる）

### 削除

- `tools/skill-tools/fb/` 配下の FB 7 件（gitignore 済み。コミットは発生しない）

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`（Step02・03・04・05）: 設定の必須範囲、copilot_cli の制約、extra の起動時検査、`--fix-final-verify` の挙動
- `workflow/agentflow/src/agentflow/cores/copilot_cli/AGENTS.md`（Step03）: 確認した CLI の版とモデル系統ごとのツール名
- `workflow/agentflow/src/agentflow/workflows/todo_runner/AGENTS.md`・`todo_detail_runner/AGENTS.md`・`common/AGENTS.md`（Step05）: `--fix-final-verify` と loop の修正反復
- `workflow/agentflow/src/agentflow/cores/AGENTS.md`（Step04）: SDK コアの新しい契約（extra の有無を返すフック）を「コアを足すとき」に追記
- 新規ルールファイルは作らない

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。各ステップの実行主体・粒度は各ステップファイルの「進め方」に書く。
- **コミット**: サブモジュール `workflow/` の中で各ステップを 1 コミット（`feat(agentflow): ...` / `fix(agentflow): ...`）にし、最後にアンブレラで `git add workflow` してポインタを更新する（2 段階。`maintenance/plugin/skills/committing/SKILL.md`）。版数は `repo-tools.yaml` 登録ツールの自動 patch バンプに任せる。
- **テスト**: アンブレラのルートで `uv run pytest workflow/agentflow`（実 API を呼ばない）。
