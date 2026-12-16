---
type: Plan Step
status: planning-research
---

# Step 3: copilot_cli コアの編集ツール・フォルダ作成の修正

## やること

Step1 の結果に沿って、次の 2 つを直す（方針は Step1 完了時にこの節へ確定させる）。

- **GPT 系で編集ツールが落ちる**: `READ_TOOLS` / `WRITE_TOOLS` にモデル系統ごとのツール名（例: `rg`、`apply_patch` 相当）を足し、`--available-tools` で系統によらず読み取り・編集が渡るようにする。系統ごとの名前を並べられない場合は、起動時（`run()` の最初）にモデル ID で判定し、編集ツールを渡せないモデルで `workspace-write` を要求されたら理由付きで失敗させる。
- **新しいフォルダを作れない**: Step1 で安全なフォルダ作成手段が見つかればそれを許可に足す。無ければ、コアが `run()` の前に親フォルダを用意することはできない（作るパスが事前に分からない）ので、`AGENTS.md` の copilot_cli の節と、todo 系ワークフローのプロンプトへの注記（copilot_cli のときだけ「新しいフォルダは作れない」）で対処する。
- **プロンプトのツール名**: `capabilities.tool_guidance`（core.py の「view / grep / glob で読み取り、書き込みは create / edit」）はシステムプロンプトに入る（todo_runner.py・todo_detail_runner/prompts.py）。`capabilities` は静的なので、特定のツール名に依存しない書き方（「読み取り・検索・作成・編集のツール」）にするか、系統ごとの名前を併記する。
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

- `workflow/agentflow/src/agentflow/cores/copilot_cli/core.py` — ツール名の一覧、`tool_guidance`（と、必要なら系統判定・フォルダ作成の許可・`--allow-all-tools` の組み直し・`can_disable_shell`）
- `workflow/agentflow/src/agentflow/cores/copilot_cli/test_copilot_cli_core.py` — 系統ごとのツール名・保護規則のテスト
- `workflow/agentflow/src/agentflow/cores/copilot_cli/AGENTS.md` — 確認した CLI の版とツール名
- `workflow/agentflow/AGENTS.md` — copilot_cli の節（制約・確認方法）とコア一覧の確認日・CLI 版
- （フォルダ作成を注記で対処する場合）`workflow/agentflow/src/agentflow/workflows/todo_runner/` と `todo_detail_runner/` のプロンプト

## 決定事項・注意点／落とし穴

| 決定                                      | 理由                                                       |
| ----------------------------------------- | ---------------------------------------------------------- |
| 疎通（minimal_agent）に書き込みは足さない | 疎通は全コア共通の読み取り専用の契約。文書で確認方法を示す |

- 注意: 保護ファイル（todo.json など）への書き込み拒否が新しい編集ツール（`apply_patch` 相当）にも効くことを必ずテストする。効かないツールは足さない。
- 注意: シェルの部分許可（`mkdir` だけ）を足す場合、今の `--allow-all-tools` のままではシェル全体が許可される。`--allow-all-tools` を外して許可を列挙する組み直しが要るか、`capabilities.can_disable_shell=True` と矛盾しないかを Step1 の結果で決める。引数で作業ディレクトリの外を指せないかも確認する。
- 注意: `deny_rules` は `read(...)` / `write(...)` の権限の種類で書かれていて、新しい編集ツールにも効くかは単体テストでは確かめられない。実 CLI で確認する。
- 注意: BYOK のモデル ID からは系統を判定できないことがある。系統判定に頼る案は、判定できないときの既定（全系統の名前を渡す）を決めておく。
- 実 API での確認は最後に 1 回（GPT 系と Claude 系で todo_runner を新しいフォルダを作る目標で）。

## ルール更新ポイント

- `workflow/agentflow/AGENTS.md` の `cores/copilot_cli` 節: モデル系統ごとのツール、フォルダ作成の可否、編集の確認方法。
- `workflow/agentflow/src/agentflow/cores/copilot_cli/AGENTS.md`: 確認した CLI の版とツール名。

## 進め方

- **実行主体**: メインエージェント。Step1 完了まで `planning-research` のまま。
- **TODO化**: 「編集ツールの修正 + テスト」「フォルダ作成の対処」「実 API での確認と文書」の 3 項目。
