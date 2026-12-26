---
type: Plan Step
---

# Step 3: auto-refactor を利用側へ移す

## やること

`workflow/auto-refactor/` を `workflow/agentflow-workflows/src/agentflow_workflows/auto_refactor/` へ移し、ほかのワークフローと同じコマンドから起動する。単独のパッケージと `auto-refactor` コマンドは無くす。

## 読むべきファイル・実行推奨Grep

**場所に依存する処理を壊さないため（優先度: 高）**

- Grep: `PROJECT_DIR|UMBRELLA_ROOT|parents\[`（`workflow/auto-refactor/`）

**呼び出し元を漏らさないため（優先度: 高）**

- Grep: `auto-refactor|auto_refactor`（アンブレラ全体）

## 触るファイル

### 変更

- `workflow/auto-refactor/` 一式の移動（コード・`prompts/`・`trials/`・`scope.toml`・`gate.toml`・`decisions.jsonl`・`config.example.toml`・テスト・文書）
- `workflow/agentflow-workflows/pyproject.toml` と `cli.py`
- CI の分担（`maintenance/scripts/` の `ci_budget.py`・`test_run_workspace_tests.py`、`.github/workflows/umbrella-check.yml` の `auto-refactor-tests`）
- アンブレラの `pyproject.toml`・`justfile`・`registry/`・`maintenance/docs/auto-refactor.md`・`running-auto-refactor` スキル

## 決定事項・注意点／落とし穴

- `coverage` は `auto-refactor` という extra にする。ほかのワークフローだけを使う人には入れない。
- モデルと費用の上限は、今までどおり専用の `config.toml` に分ける。ふだんの設定と混ぜない。
- `scope.toml` の対象外（コアと `agentflow-workflows/`）は Step 1 で入れた。移動後も残っていることを確かめる。
- テストが CI で 139〜221 秒かかり、メンバー 1 つの上限の 60 秒を超える。今は別ジョブに分けている。`auto-refactor-tests` は必須チェックの名前でもあるので、変えるなら GitHub の設定も要る。
- サブコマンド・引数・証跡の場所（`temp/auto-refactor/`）は変えない。
- 途中のキャンペーンは、作業用クローンの中のパスが古いままになる。着手前に残っていないかを確かめ、あれば扱いをユーザーに聞く。
- 判定の基準・プロンプト・モデルは変えないので、`trial` の測り直しはしない。

## 計画との差分

`workflow/` のコミットは `3b94092`。アンブレラの変更は未コミット（[Step 1 の「残っているコミット」](01-split-packages.md#残っているコミット)にまとめた）。

- `config.toml` は共有の設定と分けるので、`WORKFLOWS` の `spec` を `None` にできるようにした。共有の `config.toml` に `[workflows.auto_refactor]` を書くとエラーになる
- extra `auto-refactor` には `coverage` のほかに claude の SDK も入れる。無いまま `run`・`resume`・`trial`・`gate` を起動すると、クローンを作る前に止まる
- CI は extra を入れずに同期するので、同じものを `dev` にも書いた。無いと、コアの claude のテストが黙って飛ばされる
- CI の別ジョブは `workflow/agentflow-workflows` 全体を流す。ジョブ名 `auto-refactor-tests` と上限の 260 秒は変えていない
- 検証: 両パッケージの全テスト（383 件・422 件）、`just auto-refactor list`。変更を当てたクローンで `test`・`gate`（全検査が合格）・`trial textgraph --gate-only`。`test` で落ちたのは `agent-tooling` の 2 件だけで、`agent-compat` のコミット済みの `sourcemap.json` が古いため（この変更とは無関係）

## ルール更新ポイント

- 移した `AGENTS.md`・`README.md`、`maintenance/docs/auto-refactor.md`、`workflow/README.md`

## 作業単位

- [x] 移動と、起動方法・参照の追随

## 進め方

- **実行主体**: メイン。
- 検証: 移した全テスト、`just auto-refactor list`、クローンを作って `test` と `gate` が動くこと。課金を伴う `run` は行わない。
