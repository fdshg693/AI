---
type: Plan Step
status: implementing-done
---

# 03 設定・.env・ログの場所を作業先基準で解決する

## やること

- `common/paths.py` を、定数から解決関数に変える: `project_root()`（cwd の Git トップレベル。Git の外なら cwd）、`resolve_config_path(cli=None)`、`env_files()`、`resolve_log_dir(cli=None)`、`ensure_state_dir(project_root)`
- 設定の解決順: `--config` → `AGENTFLOW_CONFIG` → `<project_root>/.agentflow/config.toml` → `$XDG_CONFIG_HOME/agentflow/config.toml`（既定は `~/.config/...`）→ `<agentflow>/config.toml`。最初に見つかったものを使い、どれも無ければ探した場所を並べてエラーにする
- `.env` の解決: `<project_root>/.agentflow/.env` → ユーザー共通の `.env` → `<agentflow>/.env` を、あるものはすべて読む。既存の「設定済みの環境変数は上書きしない」挙動により、先に読んだ値が優先される。キーが無いときのエラー文では、探した `.env` を並べる
- ログの解決順: `--log-dir` → `AGENTFLOW_LOG_DIR` → `<project_root>/.agentflow/logs/`。`agent.jsonl`・`runs/`・`codex_home`・`cline_home`・`copilot_cli_home` は、すべてこの下に置く
- `.agentflow/` を作るときに、`.agentflow/.gitignore`（中身は `*`）を書く
- 02 で足した事前パースの既定値を、上の解決関数に差し替える（`common/cli.py` の `PathArgs`・`preparse_path_args()`。今は未指定なら `None` を返し、`load_config()` と `run_agent()` の既定 `CONFIG_FILE`／`LOG_FILE` に落ちる。`add_path_args()` の help の既定値の表示も直す）。`agentflow runs` にも同じ解決を使わせる。`runs.py` は今 `--log-file` だけを持ち `--log-dir` が無いので、`add_path_args()` 相当の `--log-dir` を足す（04 の dogfood が `agentflow runs show --log-dir ...` を使う）
- 起動時に、使った設定・`.env`・ログの場所を 1 行で表示する。`meta.json` には `config_path`（既存）に加えて `log_dir` を残す
- workdir が `project_root` を含むときは、`.agentflow/` を `protected_paths` に足す
- テストを足す: 各解決順の優先、`.env` の重ね方、`.agentflow/.gitignore` の作成、Git の外の cwd、`--commit` の起動時検査で `.agentflow/` が未コミットの差分として数えられないこと

## 読むべきファイル

- 優先（定数を使っている箇所）: `rg -n "WRAPPER_ROOT|CONFIG_FILE|LOG_FILE|ENV_FILE|HOME_DIR" workflow/agentflow/src`。コアは `claude` 以外の 5 つ（`codex`・`cline`・`copilot_cli` は home の置き場、`copilot`・`cursor` はエラー文の `ENV_FILE`）と、`runs.py` の `UMBRELLA_ROOT` と home の既定値
- 優先（ログの受け渡し）: `common/run.py` の `run_agent(log_file=)`、`common/loop.py` の `log_file`、`common/run_record.py` の `runs_dir()`。どれも `log_file` を引数で受けられるので、既定値の出どころを差し替えればよい
- `common/interface.py` の `AgentRequest`（コアに状態ディレクトリを渡す方法を決めるため）と `cores/test_core_contract.py`
- `common/git_step.py` の `check_commit_ready`（`--untracked-files=all` で未追跡のファイルも数えること）
- `common/env.py`、`common/config.py` の `load_config`（既定パス）
- 旧パスを前提にしたテスト: `rg -n "LOG_FILE|CONFIG_FILE|WRAPPER_ROOT|HOME_DIR|cline_home|codex_home|copilot_cli_home" -g 'test_*.py' workflow/agentflow/src`（例: `test_cline_core.py` の `sessionLogDir` の末尾、`test_codex_core`／`test_copilot_cli_core` の `HOME_DIR` の monkeypatch）
- `workflow/docs/coding-conventions.md`（config.toml の規約）

## 触るファイル

- 変更: `src/agentflow/common/{paths,config,env,cli,run,run_record,interface}.py`、`src/agentflow/cores/{codex,cline,copilot_cli,copilot,cursor}/core.py`、`src/agentflow/runs.py`、ワークフローのエントリ（`protected_paths` に `.agentflow/` を足す）
- 新規: `src/agentflow/common/test_paths.py`
- 変更（テスト）: 上の grep で見つかるテスト、`cores/test_core_contract.py`（契約を変える場合）
- 文書: `workflow/agentflow/AGENTS.md`、`workflow/docs/coding-conventions.md`

## 決定事項

- `project_root` は workdir ではなく cwd を基準にする。todo 系の `--workdir` の既定は cwd の下のサブフォルダ（`./todo` など）なので、workdir を基準にすると実行ごとに `.agentflow/` が散らばる
- コアの home（`codex_home` など）は、`run_agent` を通してログディレクトリを渡す。モジュールの定数 `HOME_DIR` はやめる。`AgentRequest` にフィールドを足すか、コアの設定に入れるかは、実装のときに `interface.py` の契約を読んで決める
- 注意: ログの既定の置き場が `agentflow/logs/` から作業先に移る。`project_root` は Git のトップレベルなので、`workflow/` サブモジュールの中（dogfood の `cwd=WRAPPER` を含む）で動かすと `workflow/.agentflow/logs/` に、アンブレラで動かすとアンブレラの `.agentflow/logs/` になる。既存の `agentflow/logs/` は移さず、`--log-dir workflow/agentflow/logs` で古い記録を引けると AGENTS.md に書く
- 注意: `protected_paths` で防げるのは書き換えだけで、エージェントは作業先の `.agentflow/.env` を読める。API キーは、作業先ではなくユーザー共通の `.env` か環境変数に置くよう AGENTS.md で勧める
- 注意: 作業先の `.agentflow/.env` には、このリポジトリの secretlint も `registry/local-configs.yaml` の検査も効かない。守りは `.agentflow/.gitignore` の `*` だけなので、作成をテストで固定する

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` に「設定とログの場所」節を足す（解決順の表、`.env` の重ね方、`.agentflow/` が自分を ignore すること、`.env` を置く場所の推奨、旧 `agentflow/logs/` の扱い）
- `workflow/docs/coding-conventions.md` の config.toml の項から、上の節へリンクする

## 進め方

- メインエージェントが 1 人で進める。コミットは 3 つ: (1) パスの解決とテスト、(2) コアへの home の受け渡し、(3) CLI の既定値・表示・`protected_paths`・文書

## 計画との差分

- 2026-12-04（02 完了時）: `runs.py` に `--log-dir` が無いことを「やること」に明記し、02 で入れた `PathArgs`・`preparse_path_args()` を差し替え先として書いた
- 2026-12-04（03 実行時）: `protect.py` はファイルしか守れない（ディレクトリは `IsADirectoryError`）ため、`.agentflow/` 全体ではなく `config.toml`・`.env`・`.gitignore` の 3 ファイルを保護する。足す場所は各ワークフローではなく `run_agent()`（全ワークフローに効く）。条件は「workdir と project_root のどちらかがもう一方を含む」
- 2026-12-04（03 実行時）: コアへの home の受け渡しは `AgentRequest.log_dir`（`run_agent` が `log_file` の親を渡す）と `paths.core_home()` にした。モジュール定数 `HOME_DIR`・`WRAPPER_ROOT`・`CONFIG_FILE`・`LOG_FILE`・`ENV_FILE` は廃止し、パッケージのルートは `AGENTFLOW_ROOT`
- 2026-12-04（03 実行時）: 専用 home がログディレクトリの下に移ったので、codex・copilot_cli の専用 home へのログインはログディレクトリごとに要る（共有したいなら `AGENTFLOW_LOG_DIR`）。AGENTS.md の「設定とログの場所」に記載
- 2026-12-04（03 実行時）: コミットは 3 つではなく 2 つ（コード＋テスト、文書）。定数の廃止で途中の状態では import が壊れるため
