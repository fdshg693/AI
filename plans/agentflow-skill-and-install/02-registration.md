---
type: Plan Step
status: implementing-done
---

# Step 2: ツールの登録と、検査・バンプ・CI の対応

## やること

`agentflow` を `repo-tools.yaml` に登録し、`tools/`・`agent-compat/` だけを見ている検査・生成・自動バンプ・CI の対象に `workflow/` を加える。あわせて、自動バンプの対象から漏れている `agent-logs` を直す。

## 読むべきファイル・実行推奨Grep

**先例の変更範囲を確認するため（優先度: 高）**

- 実行: `git show 5ba2c2c` — `agent-compat-tools` と `agent-logs` を登録したときの差分
- 読む: `registry/repo-tools.yaml` — 冒頭コメントの対象範囲と `agent-logs` のエントリ

**対象範囲を決めているコードを確認するため（優先度: 高）**

- 読む: `maintenance/scripts/precommit/__main__.py` — `GITLINKS`、`tool-version-bump` と検査 2 件の glob
- 読む: `maintenance/scripts/skill/check/check_skill_repo_tools.py` — `TOOLS_PATH_PATTERN`
- Grep: `agent-compat` を `maintenance/scripts`・`lefthook.yml`・`.github/workflows` で — 列挙の漏れを探す

**インストールの動きを確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/repo_tools/load.py` の `install_repo_tools` — `install` の文字列をアンブレラのルートで `shell=True` で実行する

## 触るファイル

- 変更: `registry/repo-tools.yaml` — `agentflow`（`path`・`install`・`description: workflow/agentflow/pyproject.toml#project.description`）と、冒頭コメントの対象範囲
- 変更: `maintenance/scripts/precommit/__main__.py` — `GITLINKS` に `workflow`、`tool-version-bump` の glob に `workflow/**` と `agent-compat/**`、検査 2 件の glob に `workflow/**/pyproject.toml`
- 変更: `lefthook.yml` — `precommit_fix_glob` に `workflow`（ポインタ更新で集約生成を動かす）
- 変更: `maintenance/scripts/skill/check/check_skill_repo_tools.py` — パターンに `workflow/<name>` を足す。docstring とエラー文も合わせる
- 変更: `maintenance/scripts/tests/test_precommit_main.py` — `workflow` のポインタ更新で集約生成が、`workflow/agentflow/` と `agent-compat/logs/agent-logs/` の変更でバンプが選ばれること
- 新規: `maintenance/scripts/tests/test_check_skill_repo_tools.py` — `workflow/agentflow[claude]` を登録済みと判定し、未登録の `workflow/<name>` を検出し、`.github/workflows/...` に反応しないこと
- 変更: `.github/workflows/skill-site.yml` — push と pull_request の `paths` に `workflow`
- 変更: `.github/workflows/umbrella-check.yml` — 生成物の差分検査の除外に `workflow`（サブモジュールの中は直後の `submodule foreach` が見る）
- 変更（`agent-compat/`）: `logs/agent-logs/agent_logs/__init__.py` — `__version__` を `pyproject.toml` から読む。`--version` がマニフェストと一致するテストも足す
- 生成: ルートの `repo-tools.yaml`、`agent-compat/logs/agent-logs/pyproject.toml` の版数、`uv.lock`（`agent-logs` の版数が上がるので差分が出る）

## 決定事項・注意点／落とし穴

| 決定                                                        | 理由                                                                                                                                                                           |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `install` の中は二重引用符で囲み、YAML 側を単一引用符にする | `[claude]` をシェルに展開させないため。単一引用符は Windows の `cmd.exe` で引用符として働かない。二重引用符の形は Linux の `sh` で実際に入ることを確認済み（Windows は未確認） |
| extra は 1 つだけにする                                     | `meta.requires_install` はカンマ区切りで読まれるので、`[claude,codex]` と書くと途中で分割される                                                                                |
| `ai-tools.yaml` はこのステップで触らない                    | 実体の無いプラグインを登録すると生成と検査が失敗する                                                                                                                           |

- `GITLINKS` に入ると、`workflow/` に未コミットの変更や未追跡ファイルがある間、集約生成を伴うアンブレラのコミットが止まる。`skills`・`tools`・`agent-compat` と同じ制約。ドッグフーディングの findings を書きかけで置いているときに当たりやすい。
- 登録後は `workflow/agentflow/` を触るコミットごとに patch が上がり、`uv.lock` も変わる。`dogfood/` の記録だけでも上がる。版数はプランで固定せず、フックに任せる。
- 引数なしの `skill-tools install-tools` は登録済みの全ツールを入れるので、登録後は agentflow（332MB）も入る。
- `agent-logs` は登録済みなのにバンプの glob に入っておらず、変更後も 0.1.0 のまま。過去の変更分はさかのぼって数えず、次のコミットから 1 つずつ上げる。
- `__version__` の直書きをやめるコミットで最初のバンプが起きる。先に `precommit/__main__.py` の glob を作業ツリーで直しておく（フックはアンブレラの作業ツリーのスクリプトを使う）。
- `skill-site.yml` の `paths` には `agent-compat` も無い。これはこのプランの対象外。

## ルール更新ポイント

- 文書の更新は Step4 にまとめる。`registry/repo-tools.yaml` の冒頭コメントだけはこのステップで直す。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 2 項目。まず `agent-compat/` で `agent-logs` の修正をコミットし、`pyproject.toml` の版数と `uv run agent-logs --version` が揃って 0.1.1 以降に上がったことを見る。次に下を確かめてから、Step1 と `agent-compat` のポインタ更新・`uv.lock` と一緒にアンブレラでコミットする。
  - 先に `just --justfile maintenance/scripts/justfile registry-compat` でルートの `repo-tools.yaml` を作り直す。`test_registered_cli_versions.py` はこのコピーを読むので、飛ばすと `agentflow` が検査されないまま通る
  - `uv run pytest maintenance/scripts/tests` が通る（`test_registered_cli_versions.py` に `agentflow` が入る）
  - `just --justfile maintenance/scripts/justfile skill-repo-tools-check` が通る
  - `skill-tools list-tools` に `agentflow` と概要が出る
  - `UV_TOOL_DIR`・`UV_TOOL_BIN_DIR` を一時フォルダに向けて `skill-tools install-tools agentflow` を実行し、アンブレラの外で `agentflow --version` と `agentflow list` が動く

## 実行中に判明した変更

- `uv.lock`: 手元の uv が古いと、書き直しのときに先頭の `revision` も 5 から 3 へ下がる。版数の行だけを残し、`revision` は元に戻してコミットした。Step3 以降で `workflow/agentflow/` の版数が上がるときも同じ確認をする。
