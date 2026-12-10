---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-template.md](01-template.md) — 雛形 `writing-skill-web` の要約・起動・依存の契約を直す
- [x] [02-copied-skills.md](02-copied-skills.md) — 同じ経路の既存スキルへ契約を広げる
- [ ] [03-nicknames-and-hooks.md](03-nicknames-and-hooks.md) — 略記の「基本線」を文書と Claude フックから外す

# WEB参照スキルの aim 依存と起動失敗 実装プラン - 概要

> 別プロジェクト（WSL2）で `ai-sdk-docs` を使ったときの FB。スキル読み込みが `typer` 不足で落ち、要約は存在しない略記 `minimax-m3` と未設定の `OPENROUTER_API_KEY` で失敗し、失敗した要約はキャッシュの鮮度で再試行されない。A〜G は `ai-sdk-docs` の実行とファイルで確認済み。D の他スキルは grep のみ。H と配布まわりは原因未調査。

## 要件

- ページ取得は、aim も API キーも無くても全文まで成功する。要約は既定では行わない。
- 要約を有効にしたときだけ、取得した本文が aim 経由で OpenRouter に送られ料金が発生することを、スキル本文に書く。
- aim へは、利用者がモデルを指定したときだけ `--model` を渡す。略記の直書きを既定にしない。
- `requests` / `typer` は入口スクリプトの PEP 723 で宣言し、`uv run <script>.py` で解決する。起動時の download が失敗しても、スキル本文の読み込みを止めない。
- 全文を `fetched_at` で新鮮扱いにして要約まで進まない `fetch_doc_page.py`（`ai-sdk-docs`、`linear-docs`、`vercel-docs`、`apify-docs`）は、要約が要るのに要約ファイルが無ければ要約だけやり直す。雛形の `extract_doc_section.py` にはこのキャッシュは無い。
- 失敗メッセージは「aim が無い」「略記が無効」「API キーが無い」を区別し、次の一手を 1 行で出す。
- 同じ契約を雛形と、雛形からコピーした既存スキルに入れる。文書と Claude フックが特定の略記を基本線として名指ししている箇所も直す。

## 実装ステップ

1. [01-template.md](01-template.md) — `writing-skill-web` のスクリプト・テスト・本文。以後のコピーが同じ欠落を持たないようにする
2. [02-copied-skills.md](02-copied-skills.md) — aim を呼ぶコピーは挙動と meta と開示、aim を呼ばない webref コピーは起動と依存だけ
3. [03-nicknames-and-hooks.md](03-nicknames-and-hooks.md) — 01 の「略記を既定にしない」を、aim の説明文書と Claude フックへ広げる。02 と並行可

## 主要な決定事項

| 決定                                                                                                                                                                                                                                                | 理由                                                                                                                                                                                 |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 要約の既定はオフ。`--summarize` で有効化する。`--no-summarize` は残す                                                                                                                                                                               | 公開ドキュメントでも、外部送信と課金を利用者が知らないまま走らせない。既存の無効化フラグは壊さない                                                                                   |
| `--model` の省略時は aim にフラグを渡さず、その PC の `models.json` の `default` に任せる                                                                                                                                                           | 略記は gitignore された PC ごとの設定。`minimax-m3` は example にも aim の README の例（`mini-m3`）にも無い                                                                          |
| 依存解決はスキル同梱の `pyproject.toml` ではなく、入口スクリプトの PEP 723 と `uv run <script>.py`                                                                                                                                                  | `writing-skill-web` の pyproject はワークスペースのテスト用で、コピー先には置かないと書いてある。先例は `ai-chat-apps/webref_cli.py`。`uv run python <script>` は PEP 723 を読まない |
| 起動注入（`!`...``）は download が失敗しても本文を落とさない                                                                                                                                                                                        | 依存不足のときはスクリプトが始まる前に落ちる。スクリプト側の exit 0 だけでは uv が無い場合を救えない                                                                                 |
| aim を呼ぶスキルだけ `requires_repo_tools: aim`、`requires_env: OPENROUTER_API_KEY`、`requires_install`（`uv` とこのリポジトリでの aim 導入）、`requires_skills: aim-cli` を宣言する。本文に「要約時だけ」「配布先に `tools/llm/aim` は無い」と書く | meta が `none` のままだと、導入時にも実行時にも前提に気づけない。導入コマンドのパスはこのリポジトリ専用                                                                              |
| 共通ライブラリには切り出さない。雛形を直し、コピーはサイト固有の定数とサブコマンド表を残して同じ契約に合わせる                                                                                                                                      | コピーは適応済みで、雛形での上書きは各スキルの差分を消す                                                                                                                             |
| 全文が新鮮でも、`--summarize` で要約ファイルが無ければ要約だけやり直す。期限内の全文は再取得しない。対象は `fetched_at` で要約前に return する 4 つの `fetch_doc_page.py`                                                                           | 失敗しても全文が書かれ、次回は already fresh で終わる。雛形の extract と `ccusage-docs` / `kilo-code-docs` の extract にはこの return が無い                                         |
| skill-tools の unmanaged コピー、Windows パスが WSL で別 source になる件、`aim --version` と `uv tool list` のずれは対象外                                                                                                                          | FB 自身が原因未調査。ソースの契約直しとは別                                                                                                                                          |
| `cline-cli-use` の `cline-pass/minimax-m3` と skills-site の `minimax/minimax-m3` は対象外                                                                                                                                                          | 前者は Cline のモデル ID、後者は OpenRouter の実 ID。aim の略記ではない                                                                                                              |
| webref 以外の素の `python` 起動（`okf-spec` など）は対象外                                                                                                                                                                                          | 同じ「依存が欠けると読み込みが止まる」型だが、今回の雛形の外                                                                                                                         |

## 変更/新規ファイル一覧

（各ファイルの役割は各ステップを参照。新規ファイルは作らない）

### 変更

- `skills/plugins/cc-knowledge/skills/writing-skill-web/` — 雛形のスクリプト、テスト、SKILL.md、`web-patterns-reference.md`、README
- aim を呼ぶスキル: `ai-sdk-docs`、`ccusage-docs`、`linear-docs`、`vercel-docs`、`apify-docs`、`kilo-code-docs`、`vscode-copilot-docs`
- 起動と依存だけの webref コピー: `langchain-docs`、`deepseek-harness-docs`、`litellm-docs`、`replit-docs`、`claude-agent-sdk`。`ai-chat-apps` は契約を満たしていれば触らない
- `maintenance/docs/tool-companion-skills.md`、`maintenance/docs/aim-automation.md`
- `tools/llm/aim/docs/library.md`、`tools/llm/aim/README.md`。`aim-cli` の SKILL.md は略記を基本線として書いてあるときだけ
- `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/` の aim を呼ぶフックと `common/aim_client.py`。`hooks/generated/` は再生成の結果だけ。配置先へは `just hooks-update` と `just sub-agent-hooks-update`
- `tools/llm/aim/aim_cli.py` — `--help` の例が特定略記のまま残らないようにする
- 各プラグインの `CATALOG.md` — SKILL.md 変更時に lefthook が再生成する。手で書かず、出た差分を同じコミットに含める

## ルール更新ポイント

- `writing-skill-web` の SKILL.md と `web-patterns-reference.md`（Step1）: 新しい WEB 参照スキルの契約（要約は opt-in、略記を直書きしない、PEP 723、起動失敗で本文を落とさない、外部送信の開示、meta の宣言）
- `maintenance/docs/tool-companion-skills.md` と `maintenance/docs/aim-automation.md`（Step3）: 特定略記を基本線と呼ばない
- `tools/llm/aim/docs/library.md` と README（Step3）: 同じ。略記の正本は各 PC の `models.json` と `aim --list-models`
- 各スキルの `meta.version` は frontmatter を変えた SKILL.md ごとに上げる。SKILL.md を変えると lefthook がプラグインの `CATALOG.md` を再生成する（[skill-md-commits](../../maintenance/docs/skill-md-commits.md)）

## 進め方

- **TODO化**: ステップ一覧の各項目を 1 TODO にする。02 は 01 の契約が決まってから。03 は 01 の「略記を渡さない」が決まっていれば 02 と並行してよい。
- `skills/`・`tools/`・`agent-compat/` はサブモジュール。実装時はサブモジュール内でコミットしてからアンブレラでポインタを更新する。このプランの作成自体は実装着手ではない。`snapshot/` はレビュー後、実行着手前に取る。
