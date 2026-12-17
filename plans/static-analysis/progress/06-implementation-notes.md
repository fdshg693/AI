# Step6 実装メモ

> [../06-docs-and-skill.md](../06-docs-and-skill.md) の実行で決めたこと。

## 実装中の判断

- **スキル名**: `finding-refactor-targets` で確定（既存の `exploring-this-repo`・`discovering-skills` と同じ動名詞＋目的語）。同梱スクリプトは置かず、レポートの注入もしない（約 30 秒かかる `just analyze` を読み込みのたびに走らせないため）。
- **サブモジュールの `.links.yaml` には足さない**: `just analyze` はアンブレラでしか動かず、レポートもアンブレラの `temp/` にある。サブモジュール単体で開いたときにリンクしても案内しかできない。各サブモジュールにすでにある `meta` スキル（`_umbrella/maintenance-docs` 経由で `static-analysis.md` に辿れる）で足りる。
- **`AGENTS.md` には足さない**: `meta` と `exploring-this-repo` からのルーティングで届くため。概要の「入れすぎを避ける」方針どおり。
- **プランへの参照の付け替え**: プラン完了後にフォルダを消すので、`maintenance/scripts/AGENTS.md`・`analysis/__init__.py`・`ruff-analysis.toml`・`maintenance/scripts/justfile` のコメントにあった `plans/static-analysis/` への参照を `maintenance/docs/static-analysis.md` に付け替えた。
- **ルーティング**: `meta` の「選び方」に 1 行、`exploring-this-repo` の「次にどれを見るか」に「どこを直すべきか」の項目、`maintenance/plugin/README.md` にスキル名を足した。`meta`・`exploring-this-repo` は `meta.version` を 1 つ上げた。

## 完了記録

- 完了範囲: `maintenance/docs/static-analysis.md`（新規）、`maintenance/plugin/skills/finding-refactor-targets/SKILL.md`（新規）、`maintenance/docs/index.md`（`okf_docs` で再生成）、`meta`・`exploring-this-repo` スキルと `maintenance/plugin/README.md` のルーティング、プラン参照の付け替え。
- 検証: `generate_maintenance_docs_index.py` で索引に載ること、`meta` の `list_repo_meta_docs.py` の一覧に出ることを確認。`lint_plans.py` で整合を確認。コードの変更は docstring・コメントだけ。
- 計画との差分: `.links.yaml`・`AGENTS.md` は変えない判断をした（理由は上記）。それ以外は差分なし。
