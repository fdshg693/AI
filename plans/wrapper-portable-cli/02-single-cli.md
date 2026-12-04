---
type: Plan Step
status: implementing-done
---

# 02 単一の `agentflow` コマンドにする

## やること

- `workflows/registry.py` に、ワークフロー名 → `module:main` と 1 行説明の登録表 `WORKFLOWS` を置く
- `src/agentflow/cli.py` に `main()` を置く。`agentflow <workflow> [args...]` は第 1 引数で登録表を引き、そのワークフローの `main(argv)` に残りの引数を渡す。ほかに `agentflow list`（登録済みワークフローと説明）と `agentflow runs list|show`（旧 `runs.py`）を持つ
- 各ワークフローと `runs.py` の `main()` を `main(argv: Sequence[str] | None = None)` にし、`prog` を `agentflow <name>` にする。`meta.json` の argv には、このとき渡された argv の前に `agentflow <name>` を付けて残す（`sys.argv` のままだと、起動のしかたによって中身が変わるため）
- `--config`／`--log-dir` を事前にパースする: 各 `main()` は今、argparse より前に `load_config_or_exit()` を呼び、その config から `--model` の許可一覧やループ上限の既定値を作っている。そこで `common/cli.py` に `parse_known_args` で `--config`／`--log-dir` だけを先に読む小道具を足し、その結果で `load_config_or_exit(path)` を呼ぶ。本体のパーサにも同じオプションを登録して `--help` に出す。既定値の解決（環境変数・`.agentflow/` など）は 03 で入れる。このステップでは「指定されればそれを使い、無ければ従来の既定」までにする
- `pyproject.toml` に `[project.scripts] agentflow = "agentflow.cli:main"` を足す
- テストを足す: 登録表のすべてのエントリが import でき `main` を持つ、`workflows/` 配下のワークフローのフォルダがすべて登録されている、ワークフロー名が予約語（`list`・`runs`・`help`）と重ならない、`agentflow list` の出力、未知の名前でのエラー、`--config` の事前パース
- `uv tool install --editable 'workflow/agentflow[claude]'` で入れ、別のディレクトリから `agentflow list`・`agentflow minimal_agent --help` が動くことを確かめる

## 読むべきファイル

- 優先（引数の受け方と、config に依存するオプション）: `common/cli.py`（`load_config_or_exit`・`add_model_arg`・`add_loop_args`）、各ワークフローの `main()`（`todo_runner.py`・`todo_detail_runner.py`・`minimal_agent.py` の末尾）
- 優先（登録表の形を揃える）: `common/registry.py`（`CORE_MODULES` と遅延 import）
- `runs.py` の `main()` と argparse の構成（サブコマンドとしてぶら下げるため）
- `common/run_record.py` の `meta.json` の argv の書き方
- 参考: `tools/skill-tools/pyproject.toml` の `[project.scripts]`（このリポジトリの慣習）

## 触るファイル

- 新規: `src/agentflow/cli.py`、`src/agentflow/workflows/registry.py`、`src/agentflow/test_cli.py`
- 変更: 各ワークフローのエントリ（`main(argv)` にする・事前パース）、`src/agentflow/common/cli.py`、`src/agentflow/common/run_record.py`（argv）、`src/agentflow/runs.py`、`workflow/agentflow/pyproject.toml`
- 文書: `workflow/agentflow/AGENTS.md`、`src/agentflow/workflows/AGENTS.md`

## 決定事項

- サブコマンドは argparse のサブパーサにせず、「第 1 引数で登録表を引き、残りをそのまま渡す」形にする。各ワークフローの `--help` と引数の定義をワークフローの中に閉じておけ、共通オプションを二重に定義しなくて済む
- 登録表は遅延 import にする。`list` で全ワークフローを読み込まないためで、説明文は登録表の側に持つ
- `python -m agentflow.workflows.<name>.<name>` での起動も残す（`if __name__ == "__main__"`）。dogfood などが CLI をインストールしなくても動くようにするため

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md`「ワークフローの書き方」に、「新しいワークフローは `workflows/registry.py` に 1 行登録し、`main(argv)` を公開する。名前に予約語は使えない」を追記する
- `workflows/AGENTS.md` に、登録表とテスト（全フォルダが登録済み）の説明を追記する

## 進め方

- メインエージェントが 1 人で進める。コミットは 3 つ: (1) 各ワークフローの `main(argv)` 化と事前パース、(2) 登録表・CLI・テスト、(3) 文書

## 計画との差分

- 2026-12-04: `common/run_record.py` は変更不要だった（argv はそのまま記録するだけなので、`agentflow <name>` を前置するのは `common/cli.py` の `recorded_argv()` にし、各 `main()` から渡す）。各ワークフローの `main()` は `SystemExit` を投げずに終了コードを返す（`raise SystemExit(main())` は `__main__` 側）。ほかに `agentflow help [<workflow>]` を足した
- `runs.py` の案内文と AGENTS.md の「記録の読み方」は `agentflow runs` に変えた。ほかの AGENTS.md の起動例（`python -m ...`）は 04 で直す
