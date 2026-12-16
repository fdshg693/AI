---
type: Plan Step
status: implementing-done
---

# Step 1: Copilot CLI のモデル系統ごとのツール名・フォルダ作成手段の調査

## やること

copilot_cli コアが `--available-tools create edit view grep glob` を渡すと、GPT 系モデル（gpt-5.6-luna）では `view/rg/glob` しか残らず編集できない。また Claude 系でも `create` が親フォルダの無いパスで失敗し、シェルが無いのでフォルダを作れない。Step3 の修正方針を決めるために、Copilot CLI 1.0.125（手元: `~/.local/share/pnpm/bin/copilot`）の実際のツール名と挙動を確かめる。

## 調査観点

- GPT 系・Claude 系それぞれのモデルに CLI が出すツール名の一覧（編集・作成・読み取り・検索）。`apply_patch` のような別名があるか。FB の run のセッション記録 `session-state/<id>/events.jsonl` の `session.tool_baseline`（run_id `20261215T162727Z-todo_runner-69d7`。ログディレクトリは作業先の `<Git ルート>/.agentflow/logs/copilot_cli_home` で、このリポジトリの中とは限らない。まず `find ~ -path '*copilot_cli_home*' -name events.jsonl` などで場所を確かめる）をまず読む。残っていなければ、読み取り専用ではなく使い捨ての作業ディレクトリで 1 回だけ実 API を呼んで取り直す（クレジットを使うので最小限に）
- `--available-tools` に存在しないツール名を含めたときの挙動（無視か、エラーか）。系統ごとの名前を全部並べてよいか
- GPT 系の編集ツール（`apply_patch` 相当）が親フォルダを自動で作るか。Claude 系の `create` に親フォルダを作るオプションがあるか
- フォルダを作るだけの安全な手段（`--allow-tool 'shell(mkdir:*)'` のようなシェルの部分許可）があるか。あるなら `deny_rules` の保護（todo.json などの読み書き拒否）と両立するか。コアは常に `--allow-all-tools` を付けるので、shell を `--available-tools` に足すとシェル全体が許可される。部分許可を効かせるには `--allow-all-tools` を外して `--allow-tool` を列挙する必要があるか、その場合 `capabilities.can_disable_shell=True` との整合はどうなるか
- `deny_rules` の `read(...)` / `write(...)` 規則が、系統ごとの別名の編集ツール（`apply_patch` 相当）にも効くか（単体テストでは確かめられないので実機で確認する）
- BYOK（provider 付き）のモデルで、モデル ID から系統を判定できるか
- 公式文書（`copilot help`、GitHub Docs の Copilot CLI のツール・権限の節）の記述

## 調査結果

Copilot CLI 1.0.125 の既存のセッション記録（`session.tool_baseline`）と、使い捨てリポジトリでの実 API 5 回、`copilot help permissions` で確認した。詳細 → [progress/01-research-results.md](progress/01-research-results.md)

- **ツール名は系統ごとに違う**: GPT 系（surface `responses:`）は `view` / `rg` / `glob` / `apply_patch`、Claude 系（`anthropic:`）は `view` / `grep` / `glob` / `create` / `edit`。GPT 系には `create` / `edit` が無く、`grep` は `rg` に置き換わる
- **`--available-tools` の知らない名前・他系統の名前は黙って無視される**（エラーにならない）。系統ごとの名前を全部並べれば、モデル ID での系統判定は要らない（BYOK も同じ扱いにできる）
- **`apply_patch` は親フォルダを作る**。`write(<path>)` の拒否は `apply_patch` の Update にも効く（同じパッチの Add は適用され、保護ファイルの Update だけ拒否）
- **Claude 系の `create` は親フォルダを作れない**（`Parent directory ... does not exist`。引数は `path` / `file_text` だけ）
- **シェルは安全なフォルダ作成手段にならない**: `--allow-all-tools` を外して `--allow-tool write 'shell(mkdir)'` + `bash` にすると `mkdir -p` はできるが、`echo x >> protected.txt` と `cat protected.txt` が通った。パス付きの `read` / `write` 拒否はシェルに効かず、読み取り専用のコマンドは許可無しで走る
- **既存の不具合**: `read(<path>)` の拒否は検索ツールの引数のパスにだけ照合される。作業ディレクトリ全体を `grep`（Claude）/ `rg`（GPT）で検索すると保護ファイルの中身が返る。今のコアでも `.agentflow/.env` などが読め、pre-deny の約束を満たしていない
- `--deny-tool` はツール名では拒否できない（種類は `shell` / `write` / `read` / `memory` / MCP / `url`）

Step3 のやること・決定事項・触るファイルはこの結果で更新した。

## 進め方

- **実行主体**: 文書の確認は web-lookup スキルを使うサブエージェントへ委任してよい。実機のセッション記録の読み取りと最小限の実 API 確認はメインが行う。
- **TODO化**: 「既存のセッション記録の確認」「文書の確認」「必要なら実機の確認」の 3 項目。
