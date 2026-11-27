# Step 2 実装メモ: 変更系コマンドの `--all-projects`

## 計画との差分

- **共通化の置き場所**: `exit_code_for`（例外 → 終了コード）・`refuse_global_overrides`・スコープを回す `run_each`（見出し・飛ばす判定・失敗の継続・集計 `FleetTally`）はすべて `projects/fleet.py` に置いた。`cli/__init__.py` の `_exit_code` と `status` はこれを呼ぶだけ。`cli/__init__.py` から `status_cmd` を import する向きなので、`cli/__init__.py` に置くと循環する。
- **スコープを外から渡す形**: 4 コマンド（`_command_update` / `_command_sync` / `_command_hooks_update` / `_command_hooks_sync`）はもともと `scope` を引数で受け取っていたので、キーワード引数 `sources: SourceCache | None = None` を足しただけ。`None` のときは従来どおり各モジュールの `create_source` を呼ぶ（既存テストの monkeypatch を壊さない）。カタログ（`discover_catalog` / `load_hook_catalog`）も `SourceCache.catalog` で識別子ごとに 1 回にした。
- **全スコープの実行**: `cli/__init__.py` の `_run_all_projects`。スコープごとに既存の handler を呼び、成功したら 1 スコープのときと同じ `_after_scoped_command`（台帳の touch・lockfile）を通す。
- **空の一覧の扱い**: `install_skills` / `hooks.install` が空のときの例外を `EmptyInstallListError(ConfigError)`（`models.py`）にし、`--all-projects` だけが「飛ばした」に変える。1 スコープの挙動（終了コード `2`）は不変。
- **飛ばすスコープ**: `missing` / `no-manifest`（status と同じく `projects prune` の役目）、ホームとその祖先、空の一覧、選択子を管理していないスコープ。
- **選択子**: スコープごとに管理している選択子だけを渡す。どのスコープも管理していない選択子があれば、最後に `error: no scope manages ...` で終了コード `4`（タイポを黙って成功にしない）。
- **`--locked`**: プランに無かったが、lockfile はプロジェクトごとで global では使えないため `sync-skills --locked --all-projects` は終了コード `2` で拒否した。
- **ストアの更新**: 何も足さずに満たせた。`update-skills` はスコープごとにストアの entry を読み直すので、最初のプロジェクトで refresh した entry は後のプロジェクトでは `unchanged` になり、版だけを書き足す（テスト `test_linked_projects_refresh_the_store_entry_once`）。
- **テストの置き場所**: プランは `test_skills_sync.py` / `test_hooks_sync.py` も変更するとしていたが、`--all-projects` のテストはすべて `test_all_projects.py` にまとめ、既存の 2 ファイルは触っていない。
- **版**: Step1 の 0.11.0 のまま（fleet-ops で 1 回の minor）。

## 検証

- `uv run pytest tools/skill-tools/tests`: 577 passed（新規 `tests/test_all_projects.py` 11 件を含む。既存 566 件は変更なしで通過）
- `uv run ruff check` / `ruff format --check`: 問題なし
- アンブレラで `skill-tools update-skills --all-projects --dry-run` / `hooks sync --all-projects --dry-run`: この端末の台帳が空のため `(no recorded projects; ...)` を確認しただけ。複数プロジェクトの実地確認は未実施。
