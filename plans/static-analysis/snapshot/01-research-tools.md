---
type: Plan Step
status: planning-research
---

# Step 1: 解析ツールの選定

> [00-overview.md](00-overview.md) の続き。

## やること

リファクタ候補を出すための解析ツールを、観点ごとに 1 つずつ選ぶ。候補ツールの現行の仕様を Web で確かめ、このリポジトリで実際に流して件数・速度・誤検知を見る。結果は Step2〜5 のプラン本文に直接反映する。このステップではコミットするコードを書かない（試行は `temp/` で行う）。

## 調査観点・キーワード

**Python（優先度: 高）**

- 複雑度: ruff の `C90`・`PLR09xx` で足りるか、`radon`（MI・CC）・`lizard`・`complexipy`（認知的複雑度）を足す価値があるか。関数単位の数値が機械可読で取れるか
- 未使用コード: `vulture`・`deadcode`・`skylos` の比較。CLI のエントリポイント（`[project.scripts]`）、pytest のフィクスチャ、FastMCP のデコレータ登録、フックのエントリなど「外から呼ばれる」ものの誤検知をどう抑えるか（whitelist の作り方）
- 重複: `pylint --enable=duplicate-code`（similarities）と `jscpd`（Python と TS を 1 本で扱える）の比較
- import 依存・循環: `import-linter`・`grimp`・`pydeps`。ワークスペースのメンバー（`pyproject.toml` の `members`）単位で、メンバー間の依存と循環を出せるか
- 型検査（`pyright`/`basedpyright`/`ty`/`mypy`）を今回の範囲に入れるか。21 万行で型注釈がそろっていない前提で、件数が多すぎてレポートの雑音にならないか

**TS/JS（優先度: 中）**

- `knip`（未使用ファイル・export・依存）、`biome lint`、`eslint` の比較。tsconfig を持つ 8 パッケージ（`site/skills-site`、`site/openrouter-site`、`site/openrouter-site/refresher`、`tools/llm/aim2`、`tools/openrouter`、`tools/browser/pwdo`、`tools/browser/pwq`、`mcps/dynamic_prompt/admin-web`）のうち、pnpm workspace に入っていないものをパッケージ内に設定ファイルを置かずに解析できるか（置くとサブモジュール側のコミットが要る）
- 複雑度を TS でも取れるか（`lizard` は TS 対応、`biome` の `noExcessiveCognitiveComplexity`）
- 範囲の決め方: tsconfig の有無ではなく「pnpm workspace のメンバー」と「それ以外」で分ける。workspace 外で tsconfig を持つのは `mcps/dynamic_prompt/admin-web` だけ。tsconfig の無い JS パッケージ（`tools/linear-cli`、`workflow/agentflow/src/agentflow/cores/cline/bridge`、`workflow/playwright-app`、`site/skills-site/api`、`site/tools-site`）と、パッケージに属さない TS/JS（`skills/plugins/*/skills/*` のスクリプト、`agent-tooling` の `adapters/kilo`）をどう扱うか

**churn・ホットスポット（優先度: 高）**

- 「変更頻度 × 複雑度」の定番の算出方法（`code-maat`、`wily`、Adam Tornhill の hotspot 手法）。期間・正規化の決め方
- サブモジュールごとに別の git 履歴を持つ構成で、ファイルごとの変更回数をどう集めるか。`maintenance/scripts/repo_git.py` の `submodule_paths` で足りるか
- サブモジュールの履歴は 2026-11-10〜12 に始まり、それ以前は同じパスでアンブレラの履歴にある。アンブレラとサブモジュールの log を境界日をまたいで合算する方法と、gitlink（ポインタ更新）の行を外す方法を確かめる

**既存資産（優先度: 低）**

- `.codegraph/` の索引から結合度（fan-in/fan-out）を取ってスコアに使えるか
- `maintenance/scripts/skill/query/rank_skill_risk.py`（スキルのリスク順位）と出力の形・考え方を揃えられるか

**共通（優先度: 高）**

- 各ツールが Junction・gitignore をどう扱うか。ファイル一覧を引数（または一覧ファイル）で渡せるか（Step2 の「`git ls-files` で列挙」に合うか）
- Windows（PowerShell の `just`）と WSL の両方で動くか。Node 製ツールは root `package.json` の devDependencies で固定するか `pnpm dlx` にするか
- 全体の実行時間（目安: 手元で数分以内）

## 調査結果

（実行時に記入。各観点について「採用ツール・設定方針・実測件数・参照 URL」を要約で残す）

## 進め方

- **実行主体**: Web 調査はメインエージェントが `web-lookup` スキルで行う。候補ツールの試行（`temp/` に入れて件数と実行時間を見る）は観点ごとにサブエージェントへ委任してよい。採否はメインが決める。
- **TODO化**: 観点の 4 グループ（Python・TS/JS・churn・共通）をそれぞれ 1 項目にする。結果で Step2〜5 の本文（触るファイル・決定事項）を更新してから完了にする。
