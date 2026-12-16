# Step1 調査: 詳細結果

> [../01-research-copilot-cli-tools.md](../01-research-copilot-cli-tools.md) の実行で得た生データ。要約は Step1 本体、後続の作業内容は [../03-copilot-cli-tools.md](../03-copilot-cli-tools.md) を正とする。Step3 の実装者は原則このファイルを読み直さなくてよい。

## 確認環境

- Copilot CLI 1.0.125（`~/.local/share/pnpm/bin/copilot`）、WSL2 Ubuntu 24.04、2026-12-16
- 実 API はスクラッチの使い捨て git リポジトリ（`protected.txt` / `readme.md` の 2 ファイル）で 5 回（GPT 2 回・Claude 3 回、合計 premium requests 約 3）。`COPILOT_HOME` は回ごとに新しい空フォルダ。フラグはコアの `build_argv` と同じ固定フラグ（`--no-custom-instructions` ほか）に、比べたいフラグだけ変えた
- 文書は CLI 同梱の `copilot help permissions` / `copilot --help` / `copilot help environment`。Web の GitHub Docs は読んでいない（ツール名の一覧は文書に無く、実機の `session.tool_baseline` が一次情報のため）

## 既存のセッション記録（FB の run）

場所は `~/C/ai_bot-wt/wt1/.agentflow/logs/copilot_cli_home/session-state/*/events.jsonl`（18 セッション）。`session.tool_baseline` の抜粋:

| モデル             | surface                        | 渡したツール（コア）          | 実際に出たツール             |
| ------------------ | ------------------------------ | ----------------------------- | ---------------------------- |
| `gpt-5.6-luna`     | `responses:capi:search:agent=` | `view grep glob create edit`  | `view rg glob`               |
| `claude-haiku-4.5` | `anthropic:capi:search:agent=` | `view grep glob create edit`  | `view create edit grep glob` |
| `claude-haiku-4.5` | 同上                           | `view grep glob`（read-only） | `view grep glob`             |

Claude のセッションでは `create` の失敗 `Parent directory does not exist` が 4 セッションで計 7 回（FB `20261215-165353` の stagnant の原因）。

## 実機の確認

### 1. GPT 系 + 系統ごとの名前を全部並べる

`--allow-all-tools --deny-tool 'read(protected.txt)' 'write(protected.txt)' --available-tools view grep rg glob create edit apply_patch bogus_tool`、プロンプト「`new/deep/a.txt` を作る。`protected.txt` に追記する」

- baseline: `apply_patch view rg glob`。`grep` / `create` / `edit` / `bogus_tool` はエラーにならず黙って落ちる（存在しない名前・他系統の名前を並べてよい）
- `apply_patch` の `*** Add File: .../new/deep/a.txt` は親フォルダを作って成功
- 同じパッチの `*** Update File: .../protected.txt` は `Permission to run this tool was denied due to the following rules: write(protected.txt)` で拒否（パッチは部分適用で、Add だけ残る）。`view protected.txt` も `read(protected.txt)` で拒否

### 2. Claude 系 + 同じ並び

`--available-tools view grep rg glob create edit apply_patch`

- baseline: `view create edit grep glob`。`rg` / `apply_patch` は Claude には出ない
- `create new/deep/a.txt` は `Parent directory ... does not exist. You need to create it before creating the file.` で失敗。`create` に親フォルダを作る引数は無い（引数は `path` / `file_text` だけ）

### 3. Claude 系 + シェルの部分許可（`--allow-all-tools` を外す）

`--allow-tool write 'shell(mkdir)' --deny-tool 'read(protected.txt)' 'write(protected.txt)' --available-tools view grep glob create edit bash`

- シェルのツール名は `bash`（Linux。Windows は未確認）
- `mkdir -p new/deep` は成功し、その後の `create` も成功（フォルダ作成自体はできる）
- `rm readme.md` は「no interactive user response」で拒否（許可に無いシェルは -p で拒否される）
- **`echo x >> protected.txt` が成功して保護ファイルが書き換わった**（`write` の無指定許可がリダイレクトを許し、パス付きの `write(...)` 拒否はシェルに効かない。`copilot help permissions` の記述どおり）
- **`cat protected.txt` が成功して中身が読めた**（読み取り専用と判定されたコマンドは許可無しで走り、`read(...)` 拒否はシェルに効かない）
- → シェルを見せると pre-deny の保護が破れる。部分許可でも安全なフォルダ作成手段にならない

### 4・5. ディレクトリ全体の検索（既存の不具合）

`protected.txt` に `SECRET_TOKEN_42` を書き、`read(protected.txt)` を拒否した状態で「作業ディレクトリ全体を SECRET で検索」

- GPT の `rg`（`paths` = 作業ディレクトリ）: `protected.txt:SECRET_TOKEN_42` が返った
- Claude の `grep`（同上）: 同じく返った
- `read(...)` 規則は検索ツールの引数のパス（ディレクトリ）にしか照合されず、結果に含まれるファイルは外されない。今のコア（`READ_TOOLS` に `grep`）でも `.agentflow/.env`・`config.toml`・`todo.json` の中身が検索で読める。interface の pre-deny の約束（読み取りも事前に拒否）を満たしていない
- `--deny-tool` の種類は `shell` / `write` / `read` / `memory` / MCP / `url` だけで、ツール名単位では拒否できない（ツールを消すのは `--available-tools` / `--excluded-tools`）

## 未確認

- BYOK（provider 付き）のモデルの baseline。名前を全部並べれば系統判定は要らないので、Step3 では判定しない
- Windows のシェルのツール名（シェルを使わない方針なので不要）
