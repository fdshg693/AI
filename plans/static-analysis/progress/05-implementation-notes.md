# Step5 実装メモ

> [../05-hotspot-report.md](../05-hotspot-report.md) の実行で決めたこと・分かったこと。後続ステップに要る事実は Step6 の本文に反映済み。

## 実装中の判断

- **一括コミットの基準**: `skill/query/rank_skill_risk.py` の `is_bulk_commit` を import して使う（定数を複製しない）。`yaml` などの依存が付いてくるが、`analysis` group でも `dev` group でも入っていて、import は 0.4 秒以内。
- **一括コミットの rename も辿る**: `refactor(repo)` は `git mv` の再編なので、変更回数には数えないが、rename の対応（旧パス→今のパス）には使う。
- **一括の判定に使うファイル数**: gitlink の行（アンブレラのサブモジュールのポインタ）を除いた数。
- **履歴が使えないとき**: いずれかのリポジトリが浅い clone か `git log` に失敗したら、全体を「認知的複雑度のみ」の順位にする（リポジトリごとに混ぜると、変更回数 0 のファイルと履歴の無いファイルが区別できず順位が意味を持たないため）。どのリポジトリかは「解析しなかったもの」に出す。
- **関数の根拠**: 関数の行範囲（`start`〜`end`）に入る指摘。入れ子の関数の指摘は外側の関数にも入る。
- **カテゴリ別の一覧**: ファイルのホットスポット順に並べ、Markdown は 1 カテゴリ 40 件まで（`--category-limit`）。全件は `report.json` の `findings`。`--category` は Markdown のカテゴリ別と JSON の `findings` を絞り、ホットスポットの表は絞らない。
- **`--report-only`**: collector を回さず、`--out` にある結果からレポートだけ作り直す（churn は毎回取る。約 4 秒）。`--since` や `--top` を変えて読み直すとき用。

## 実測（2026-12-17、WSL2）

- churn: 10 リポジトリ、815 コミット（一括 42 件を除外）、変更のあったファイル 3,156、最大変更回数 81（コード以外を含む）。約 4 秒。`--since 2026-12-01` で 293 コミット、1.5 秒。
- Step1 の試作（962 コミット）との差は、一括コミットと、ファイル変更の無いコミット（gitlink だけのポインタ更新）を数えていないため。
- `just analyze` 全体（6 collector＋レポート）: 約 28 秒。
- 上位 20 件: ファイルは `workflow/agentflow/src/agentflow/runs.py`（13 回・認知的 178）、`agent-tooling/hooks/build/build.py`、`tools/textgraph/textgraph/check.py`、skill-tools の `install/`・`cli/` が並び、関数は `runs.py` の `cmd_show`・`show_iteration`、skill-tools の `_command_config_explain` が上位。変更回数と複雑度の両方が高いものが上に来ており、明らかにおかしい順位は無かったのでスコア式は変えていない。

## 完了記録

- 完了範囲: `analysis/churn.py`・`score.py`・`report.py`、`__main__.py` の引数（`--report-only`・`--since`・`--top`・`--category`・`--category-limit`）、テスト（`tests/test_analysis_churn.py` 5 本、`tests/test_analysis_score.py` 5 本。git の出力・collector の結果をフィクスチャで与える）、`maintenance/scripts/AGENTS.md` の追記。
- 検証: `uv run pytest tests`（maintenance/scripts）182 passed, 1 skipped。`ruff check`／`ruff format`、解析用プロファイルでの自己検査は指摘なし。`just analyze` で 6 collector とレポートが成功、`just analyze --report-only --since 2026-12-01 --top 5` も成功。
- 未確認: Windows の PowerShell からの実行と、浅い clone での実際のフォールバック（フィクスチャのテストのみ）。
- 計画との差分: なし（引数の追加は計画の範囲内。判断の詳細は上記）。
