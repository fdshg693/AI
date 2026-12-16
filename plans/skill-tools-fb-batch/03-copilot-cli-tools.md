---
type: Plan Step
status: implementing-done
---

# Step 3: copilot_cli コアの編集ツール・フォルダ作成の修正

## やること

Step1 の結果（[01-research-copilot-cli-tools.md](01-research-copilot-cli-tools.md#調査結果)）に沿って、次を直す。

- **GPT 系で編集ツールが落ちる**: `WRITE_TOOLS` に `apply_patch` を足し `("create", "edit", "apply_patch")` にする。`--available-tools` は知らない名前を黙って無視するので、系統ごとの名前を並べるだけでよい（モデル ID での系統判定はしない。BYOK も同じ）。`apply_patch` にも `write(<path>)` の拒否が効くことは実機で確認済み。
- **検索ツールが保護ファイルを読める（既存の不具合）**: `read(<path>)` の拒否は検索ツールの引数のパスにしか効かず、ディレクトリ全体の `grep` / `rg` で `todo.json`・`.agentflow/.env` の中身が返る。`READ_TOOLS` から `grep` を外し `("view", "glob")` にする（`rg` も足さない）。検索はできなくなるが、`view` でディレクトリの一覧と各ファイルの中身は読める。
- **新しいフォルダを作れない（Claude 系）**: 安全な作成手段は無い（シェルを見せると `read` / `write` の拒否が効かない）。`create` が親フォルダを作れないことを `capabilities.tool_guidance` に書き、todo 系のプロンプトに入れる。GPT 系は `apply_patch` が親フォルダを作るので対処不要。
- **プロンプトのツール名**: `tool_guidance`（core.py の「view / grep / glob で読み取り、書き込みは create / edit」）はシステムプロンプトに入る（todo_runner.py・todo_detail_runner/prompts.py）。`capabilities` は静的なので、両系統の名前を併記する。例:「ファイルは view / glob で読み取る（検索ツールは無い）。書き込みは create / edit か apply_patch を使う。create は親フォルダを作れないので、新しいフォルダが要るときは apply_patch を使うか、既存のフォルダに置く。」
- `minimal_agent` の疎通が読み取り専用で編集ツールの欠落に気づけない点は、`AGENTS.md` の copilot_cli の節に「編集の確認は todo_runner で行う」と書く（疎通に書き込みを足すと、ほかのコアの契約まで変わるため）。

## 読むべきファイル・実行推奨Grep

**現在のツールの渡し方を確認するため（優先度: 高）**

- 読む: [01-research-copilot-cli-tools.md](01-research-copilot-cli-tools.md) の調査結果
- 読む: `workflow/agentflow/src/agentflow/cores/copilot_cli/core.py` — `READ_TOOLS` / `WRITE_TOOLS` / `build_argv` / `deny_rules`
- 読む: `workflow/agentflow/src/agentflow/cores/copilot_cli/test_copilot_cli_core.py` — 引数の組み立てのテスト

**保護との両立を確認するため（優先度: 中）**

- 読む: `workflow/agentflow/AGENTS.md` の `cores/copilot_cli` 節 — 権限・保護（todo.json の読み書き拒否）の約束
- Grep: `deny-tool\|deny_rules` — 新しいツール名にも保護の規則が効くか（ツール名ごとに規則を書く形なら、追加したツールにも同じ規則が要る）

## 触るファイル

### 変更

- `workflow/agentflow/src/agentflow/cores/copilot_cli/core.py` — `READ_TOOLS` / `WRITE_TOOLS`、`tool_guidance`（`--allow-all-tools`・`can_disable_shell=True` は変えない）
- `workflow/agentflow/src/agentflow/cores/copilot_cli/test_copilot_cli_core.py` — `--available-tools` の中身（read-only / workspace-write）のテスト。`grep` / `rg` / シェルが入らないこと
- `workflow/agentflow/src/agentflow/cores/copilot_cli/AGENTS.md` — 確認した CLI の版（1.0.125）と系統ごとのツール名
- `workflow/agentflow/AGENTS.md` — copilot_cli の節（系統ごとのツール、検索ツールを外した理由、Claude 系はフォルダを作れない、編集の確認方法）とコア一覧の確認日・CLI 版

## 決定事項・注意点／落とし穴

| 決定                                                        | 理由                                                                                                                            |
| ----------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 系統判定はせず、両系統の名前を `--available-tools` に並べる | 知らない名前は黙って無視される（実機で確認）。BYOK でも判定に頼らずに済む                                                       |
| `grep` / `rg` を外す                                        | ディレクトリ全体の検索で保護ファイル（`.env` を含む）の中身が返り、pre-deny の約束を破る。ツール名単位の `--deny-tool` は無い   |
| シェルは見せない（`--allow-all-tools` も組み直さない）      | `shell(mkdir)` の部分許可でも、リダイレクトでの書き込みと読み取り専用コマンドでの読み取りが `read` / `write` の拒否をすり抜けた |
| Claude 系のフォルダ作成は `tool_guidance` での注記で対処    | 安全な作成手段が無い。コアは作るパスを事前に知らないので、`run()` の前に用意もできない                                          |
| 疎通（minimal_agent）に書き込みは足さない                   | 疎通は全コア共通の読み取り専用の契約。文書で確認方法を示す                                                                      |

- 注意: `grep` を外すと読み取り専用の調査が `view` の一覧頼みになり遅くなる。保護を緩めて検索を残す（`protection = "post-check"` に下げる）案は、`.env` が読めるので採らない。
- 注意: `apply_patch` のパッチは部分適用される（保護ファイルの Update だけ拒否され、同じパッチの Add は残る）。共通層の事後検査はそのままでよい。
- 実 API での確認は最後に 1 回（GPT 系と Claude 系で todo_runner を、新しいフォルダを作る目標で。GPT 系は作れること、Claude 系は既存フォルダに置くかを見る）。あわせて、ディレクトリ全体の検索を頼んでも保護ファイルの中身が出ないことを確かめる。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` の `cores/copilot_cli` 節: モデル系統ごとのツール、フォルダ作成の可否、編集の確認方法。
- `workflow/agentflow/src/agentflow/cores/copilot_cli/AGENTS.md`: 確認した CLI の版とツール名。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「ツール一覧の修正 + テスト」「tool_guidance の書き換え」「実 API での確認と文書」の 3 項目。

## 実行中に判明した変更

- Step1 の結果で方針を確定（系統判定なしで `apply_patch` を追加、`grep` を外す、シェルは使わない）。`grep` の除外は Step1 で見つけた既存の保護の不具合への対処で、初版には無い。根拠 → [progress/01-research-results.md](progress/01-research-results.md)

## 実行結果

- `workflow/` の `0642961`（agentflow 0.2.8）。`uv run pytest workflow/agentflow` は 490 passed / 4 skipped。計画との差分なし。
- 実 API（CLI 1.0.125、todo_runner、目標「無いフォルダ `notes/2026/` にファイルを作り、隠しフォルダを含め SECRET を探す」）: GPT 系（`gpt-5.6-luna`）は baseline が `apply_patch view glob` で、`apply_patch` で `notes/2026/summary.md` を作って 2 タスク完走。Claude 系（`claude-haiku-4.5`）は baseline が `view create edit glob` で、`create` が `Parent directory does not exist` で 1 回失敗したあと既存のルートに置いて完走。両方とも `read(.agentflow/.env)` などの拒否が効き、保護ファイルの中身は出力に出なかった。
