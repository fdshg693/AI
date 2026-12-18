---
type: Plan Step
status: implementing-done
---

# Step 3: ruff の機械的な指摘を一掃する

## やること

- カテゴリ `bug-risk`・`simplification`・`performance`・`lint`（ruff。2026-12-18 時点で約 230 件。主なルールは PERF401 55・B904 42・SIM105 33・B905 26・SIM117 12）を、リポジトリごとの実行で直す。Step 2 で直したチャンク（`workflow/automation/` の 8 件）は除く。`workflow/automation/` に残る B008 6・SIM115 2 は下の決定事項のとおり誤検知として扱う。
- 実行を Claude と Codex に交互に割り当てる。指摘が 5 件未満のリポジトリ（`templates`・`infra` など）は agentflow に回さず、トリアージでメインのエージェントがまとめて直すか持ち越す。

## 割り当て（実績。開始時の `just analyze` は 221 件）

| 実行（slug）      | `--repo`         | 対象                                                                          | 件数 / ファイル / タスク | モデル |
| ----------------- | ---------------- | ----------------------------------------------------------------------------- | -----------------------: | ------ |
| ruff-workflow     | workflow         | `agentflow/`・`issue-to-pr/`・`playwright-app/`                               |                7 / 6 / 6 | sonnet |
| ruff-maintenance  | .                | `maintenance/`                                                                |             21 / 12 / 10 | terra  |
| ruff-mcps         | mcps             | `dynamic_prompt/`・`memo/`                                                    |              23 / 11 / 6 | sonnet |
| ruff-agent-compat | agent-compat     | `hooks/agent-tooling/`・`logs/agent-logs/`                                    |              27 / 18 / 9 | terra  |
| ruff-tools-a      | tools            | `skill-tools/`・`textgraph/`・`vscode-profiles/`・`pyinspect/`                |              21 / 17 / 6 | sonnet |
| ruff-tools-b      | tools            | `web-research/`・`llm/`・`azspeech/`・`ai-usage/`・`interactive-cli-wrapper/` |             40 / 24 / 10 | terra  |
| ruff-skills-a     | skills           | 複製のある補助スクリプト（複製の組を 1 タスクにした）                         |              20 / 17 / 6 | sonnet |
| ruff-skills-b     | skills           | ページ取得・レポート系スクリプト                                              |              34 / 22 / 9 | terra  |
| （手で直した）    | infra・templates | 5 件未満のリポジトリ                                                          |                    6 / 5 | —      |

残り 22 件は直さない: B008 9（解析の設定で消した）・SIM115 6・B023 7（下の決定事項）。

## 読むべきファイル・実行推奨Grep

**ルールの直し方をそろえるため（優先度: 高）**

- 読む: ruff のルール説明（`uv run ruff rule B904` など。B904・B905・SIM105・SIM117・PERF401・B008・B023）— 目標文に 1 行ずつ直し方を書く。B905 は `strict=` の値で振る舞いが変わる（`strict=True` は長さ違いで例外）ので、既定は `strict=False` で振る舞いを保つと書く。B008・B023 は書き換えで意味が変わりうるので、直し方を個別に指示するか対象から外す
- 読む: Step 2 で決めた目標文テンプレートと 1 実行の上限（[02-pilot-ab.md](02-pilot-ab.md) の「決めたテンプレートと上限」）。1 ファイル = 1 タスク、10 ファイル・30 件まで、`--max-iterations` はファイル数 + 2。最初の 2 実行の後、1 タスクを 2〜3 ファイルにまとめて反復の固定費を減らせるかを見直す

**検証の範囲を決めるため（優先度: 中）**

- 読む: 各リポジトリのパッケージのテストの有無。テストの無いスキルのスクリプトは `ruff-only` プリセット
- 読む: アンブレラの `pyproject.toml` の `[tool.ruff.lint]` — 解析の ruff の設定（`maintenance/scripts/analysis/`）とリポジトリの ruff の設定が違う。検証には後者を使い、解消の確認は `just analyze --only ruff`

## 触るファイル

### 変更

- 上の割り当て表の各リポジトリの Python ファイル（開始時に `report.json` から確定し、各実行の目標文に列挙する）
- `workflow/agentflow/dogfood/findings/<run_id>.md`（実行ごとに新規）
- `plans/refactor-sweep-agentflow/progress/03-ruff.md`（新規。割り当てと比較の数値）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                                                                                                                                                                                 | 理由                                                                                                                                                               |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| 1 実行の対象はルールの混在を許すが、1 リポジトリに限る                                                                                                                                                                                                                                               | dogfood.py の worktree が 1 リポジトリ単位                                                                                                                         |
| B905 は `strict=False` を既定にし、長さが同じと分かっている箇所だけ `strict=True` にするとは**しない**                                                                                                                                                                                               | 判断の余地を残すとモデルでぶれる。振る舞いを変えない                                                                                                               |
| 直せない・直すと振る舞いが変わる指摘は、変えずに NEXT.md に理由を書かせる                                                                                                                                                                                                                            | 無理な書き換えを防ぐ。トリアージの材料にする                                                                                                                       |
| B008 のうち `typer.Option` / `typer.Argument`（`tools/llm/my-agents`・`workflow/automation` の 9 件）は直さない。開始時にメインのエージェントが `maintenance/scripts/analysis/ruff-analysis.toml` の `[lint.flake8-bugbear] extend-immutable-calls` に `typer.Option`・`typer.Argument` を足して消す | typer の定型で、書き換えると CLI の書き方が変わる（Step 2）。`# noqa` や `EXCLUDE_PATTERNS` ではなく、ルールの設定で誤検知を外す                                   |
| SIM115 の `NamedTemporaryFile(delete=False)` を `with stream:` で閉じている箇所は直さない（目標文で除外する）。ほかの SIM115（`tools/web-research/*/output.py`・`pyinspect` の `cache.py`）は開始時に中身を見て決める                                                                                | `with` に入れ替えると write の失敗時に一時ファイルを消す `finally` との順序が変わる（Step 2）                                                                      |
| SIM115 のうちロックファイル 4 件（`pyinspect` の `cache.py`、`awsdocs`・`gdevdocs`・`mslearn` の `output.py`）も直さない                                                                                                                                                                             | `finally` でロックを外してから閉じる作り。`with` に入れ替えても得るものが無く、字下げが変わるだけ。3 つの `output.py` はほぼ同じ複製なので Step 5 の対象として見る |
| B023 7 件（`skill-tools` の `workflows/__init__.py` の `add_skill`）は直さない                                                                                                                                                                                                                       | 定義した反復の中でしか呼ばない再帰関数で、誤検知。関数の分割（Step 7）をすれば消える                                                                               |

- `skills/` のスクリプトの多くは `intentional-copy`（スキルの単体配布のための複製）。片方だけ直すと複製がずれる。jscpd の `intentional-copy` に当たるファイルは、複製元と複製先を同じ実行で同じように直すか、対象から外す（開始時に report の intentional-copy を突き合わせる）。
- `tools/` 配下のツールは `skill-tools` のスナップショットや配布物に影響することがある。`CHANGELOG.md` を持つツールは、振る舞いを変えない限り追記しない。
- `maintenance/` はアンブレラの作業ブランチを直接 worktree にする。lefthook はアンブレラの取り込み時に走る。
- 同じリポジトリの実行（`ruff-tools-a`/`-b`、`ruff-skills` の 2 分割）は直列にする。前の実行を取り込んでから次を `start` する（`--base HEAD` が前の取り込みを含むように）。同時に走らせてよいのは別リポジトリの実行だけ。
- `agent-compat/hooks/agent-tooling/` のフックの正本を変えると `generated/` の作り直しが要る。worktree のコミットは `--no-verify` で lefthook が走らないので、取り込み時に生成物を作り直し、取り込み後に `just hooks-update && just sub-agent-hooks-update` を流す（`maintenance/docs/hook-distribution.md`）。
- `registry/repo-tools.yaml` に登録したツールは、取り込みの pre-commit で patch 版が自動で上がる。workspace のメンバーならアンブレラの `uv.lock` も変わる。想定内の差分として取り込む。

## ルール更新ポイント

- なし（目標文の改善は後続 STEP に直接反映する）

## 進め方

- **実行主体**: 選定・目標文・レビュー・取り込みはメインのエージェント、書き換えは agentflow。同時に 2 実行まで。
- **TODO化**: 割り当て表の 1 行 = 1 TODO（概要の「各 STEP の共通手順」の 2〜7）。最後に「トリアージ」の 1 TODO。

## 実行中に判明した変更

- 1 実行の上限は「10 ファイル・30 件」から「10 タスク、1 タスク 2〜3 ファイル」に変えた。40 件・24 ファイルでも 10 反復で終わり、1 ファイルあたりの費用は約半分になった。[02-pilot-ab.md](02-pilot-ab.md) の表と概要に反映済み。
- 指摘を 1 つ直すと隠れていた次の指摘が出ることがある（SIM102 → PERF401、SIM114 → SIM108）。後続の STEP では、まとめた後の形まで目標文に書き、取り込み時に解析用の設定で ruff を流し直す（概要の共通手順に反映済み）。
- agent-tooling の `generated/` は worktree で作ると整形がずれる。取り込み時にメインで `generate` を流し直す（概要の共通手順に反映済み）。
- 検証は、プリセットの代わりに `none` と `--verify` で組んだ。複数パッケージのテストを 1 実行で流すため（`--package` は 1 つしか取れない）と、整形を対象ファイルに限るため。
- `just analyze` の前後の件数と実行ごとの数値は [progress/03-ruff.md](progress/03-ruff.md)。
