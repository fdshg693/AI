---
type: Plan Step
status: ready
---

# Step 3: ruff の機械的な指摘を一掃する

## やること

- カテゴリ `bug-risk`・`simplification`・`performance`・`lint`（ruff。2026-12-18 時点で約 230 件。主なルールは PERF401 55・B904 42・SIM105 33・B905 26・SIM117 12）を、リポジトリごとの実行で直す。Step 2 で直したチャンク（`workflow/automation/` の 8 件）は除く。`workflow/automation/` に残る B008 6・SIM115 2 は下の決定事項のとおり誤検知として扱う。
- 実行を Claude と Codex に交互に割り当てる。指摘が 5 件未満のリポジトリ（`templates`・`infra` など）は agentflow に回さず、トリアージでメインのエージェントがまとめて直すか持ち越す。

## 割り当て（初版。開始時に `just analyze` の結果で更新する）

| 実行（slug）      | `--repo`     | 対象                                                              |                       件数の目安 | モデル         |
| ----------------- | ------------ | ----------------------------------------------------------------- | -------------------------------: | -------------- |
| ruff-tools-a      | tools        | `skill-tools/`・`textgraph/`・`vscode-profiles/`・`pyinspect/`    |                            約 30 | sonnet         |
| ruff-tools-b      | tools        | `web-research/`・`llm/`・`azspeech/` ほか                         | 約 40（多ければ 2 実行に分ける） | terra          |
| ruff-skills       | skills       | `plugins/*/skills/*/scripts/`                                     |          約 55（2 実行に分ける） | sonnet / terra |
| ruff-agent-compat | agent-compat | `hooks/`・`logs/`                                                 |                            約 27 | terra          |
| ruff-workflow     | workflow     | `agentflow/`・`issue-to-pr/` ほか（`automation/` は Step 2 で済） |                            約 15 | sonnet         |
| ruff-maintenance  | .            | `maintenance/scripts/`                                            |          約 21（PERF401 が中心） | terra          |
| ruff-mcps         | mcps         | `dynamic_prompt/`・`memo/`                                        |                            約 23 | sonnet         |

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

| 決定                                                                                                                                                                                                                                                                                                 | 理由                                                                                                                             |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| 1 実行の対象はルールの混在を許すが、1 リポジトリに限る                                                                                                                                                                                                                                               | dogfood.py の worktree が 1 リポジトリ単位                                                                                       |
| B905 は `strict=False` を既定にし、長さが同じと分かっている箇所だけ `strict=True` にするとは**しない**                                                                                                                                                                                               | 判断の余地を残すとモデルでぶれる。振る舞いを変えない                                                                             |
| 直せない・直すと振る舞いが変わる指摘は、変えずに NEXT.md に理由を書かせる                                                                                                                                                                                                                            | 無理な書き換えを防ぐ。トリアージの材料にする                                                                                     |
| B008 のうち `typer.Option` / `typer.Argument`（`tools/llm/my-agents`・`workflow/automation` の 9 件）は直さない。開始時にメインのエージェントが `maintenance/scripts/analysis/ruff-analysis.toml` の `[lint.flake8-bugbear] extend-immutable-calls` に `typer.Option`・`typer.Argument` を足して消す | typer の定型で、書き換えると CLI の書き方が変わる（Step 2）。`# noqa` や `EXCLUDE_PATTERNS` ではなく、ルールの設定で誤検知を外す |
| SIM115 の `NamedTemporaryFile(delete=False)` を `with stream:` で閉じている箇所は直さない（目標文で除外する）。ほかの SIM115（`tools/web-research/*/output.py`・`pyinspect` の `cache.py`）は開始時に中身を見て決める                                                                                | `with` に入れ替えると write の失敗時に一時ファイルを消す `finally` との順序が変わる（Step 2）                                    |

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
