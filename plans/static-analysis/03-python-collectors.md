---
type: Plan Step
status: planning-research
---

# Step 3: Python の追加 collector

> [00-overview.md](00-overview.md) の続き。採用ツールは [01-research-tools.md](01-research-tools.md) の結果で確定させる（下は仮置き）。

## やること

Step1 で採用した Python ツールを、Step2 の指摘形式を返す collector として足す。観点は次の 3 つ（型検査は Step1 で範囲に入れると決めた場合だけ）。

- 未使用コード（関数・クラス・import・到達不能コード）
- 重複コード（ファイルをまたぐコピペ）
- import 依存（ワークスペースのメンバー間の依存と循環）

## 読むべきファイル・実行推奨Grep

**外から呼ばれるため「未使用」に見えるものを洗い出すため（優先度: 高）**

- Grep: 各 `pyproject.toml` の `[project.scripts]` — CLI のエントリポイント
- Grep: `@mcp.tool`・`@app.`・`@pytest.fixture`・`conftest.py` — デコレータで登録される関数
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/` のエントリ — フックとして外部から起動される関数
- 読む: `maintenance/scripts/precommit/__main__.py` の `FIX_TASKS`/`CHECK_TASKS` — 文字列や表で参照される `main()`

**依存の単位を決めるため（優先度: 中）**

- 読む: `pyproject.toml` の `[tool.uv.workspace] members` と `maintenance/docs/uv-workspace.md`
- 読む: `workflow/issue-to-pr` から `workflow/claude-docker` への path 依存 — メンバー外の依存の扱い

## 触るファイル

- 新規: `maintenance/scripts/analysis/collectors/deadcode.py`（ツール名は Step1 で確定）
- 新規: `maintenance/scripts/analysis/collectors/duplication.py`
- 新規: `maintenance/scripts/analysis/collectors/imports.py`
- 新規: `maintenance/scripts/analysis/whitelist/`（未使用コード検出の誤検知を抑える一覧。形式は採用ツールに合わせる）
- 新規: `maintenance/scripts/tests/test_analysis_collectors_*.py`
- 変更: `pyproject.toml`・`uv.lock` — Step2 で足りなかったツールがあれば `analysis` group に追加

## 決定事項・注意点／落とし穴

- 未使用コードの検出は誤検知が多い前提で、信頼度の閾値を設けてレポートでは「要確認」として出す。自動削除はしない
- whitelist はアンブレラ側に置き、サブモジュールの中にツール固有の設定ファイルを置かない（置くと 2 段階コミットが増え、サブモジュール単体の利用者に関係ない設定が混ざる）
- 重複検出の最小トークン数・行数は Step1 の実測で決める。テストコード・プランのサンプル（`plans/references/`、`templates/starter/`）は意図的な重複が多いので、除外するか別カテゴリにする
- import 依存は「メンバー間の循環」と「本来依存しないはずの方向（例: `tools/` → `workflow/`）」を指摘にする。後者の禁止方向は `maintenance/docs/repo-layout.md` の境界から起こし、確定しないものは入れない
- collector 1 つが失敗しても他を止めない。失敗はレポートに「実行できなかった collector」として残す
- テストは、ツールの出力をフィクスチャで与えて解析部分だけを試す。CI は `analysis` group を入れないので、ツールの実物を呼ぶテストは置かない（置くならツールが無いとき skip する）
- 重複検出は Step2 の除外一覧（`hooks/generated/` など）を必ず通す。通さないと結果が生成物の複製で埋まる

## ルール更新ポイント

- なし（規約は Step6 の `maintenance/docs/static-analysis.md` にまとめる）

## 進め方

- **実行主体**: メインエージェントが進める。誤検知の洗い出し（どのシンボルが外から呼ばれているか）はサブエージェントに Grep を委任してよい。
- **TODO化**: collector 1 つ = 1 項目（未使用コード、重複、import 依存）。
