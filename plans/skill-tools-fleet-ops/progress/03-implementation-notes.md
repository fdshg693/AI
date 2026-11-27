# Step 3 実装メモ: `sync-skills --update` / `hooks sync --update`

## 計画との差分

- **update の分割**: `_command_update` を `_plan_update`（drift 検査と表示。何も書かない）と `_apply_update`（`execute_install`・ストアの refresh・版の書き足し・イベント記録）に分け、計画の中身を `_UpdatePlan` に持たせた。source の一致確認は `_entries_matching_source` に切り出した。分割後、既存の 577 件が変更なしで通ることを確認してから sync に足した。
- **skills の順**: 事前検査は「削除の drift → 更新の drift → 追加の配置先」の順で全段を先に行い、適用は「削除 → 更新 → 追加」で段ごとのトランザクション（計画どおり）。`(no changes)` は削除・追加・実際の更新（`unchanged` だけでない）が無いときに出す。`--update` のときは `unchanged` の行も `update-skills` と同じく出す。
- **hooks は 1 トランザクション**: 計画は段ごとの実行としていたが、既存の `hooks sync` も `hooks update` も `apply_hook_changes` 1 回（削除 + 入れ直しを 1 トランザクション）なので、削除・更新・追加をまとめて 1 回の `apply_hook_changes` に渡した。事前検査は自然に全段が先になり、途中失敗の状態も残らない。更新の段の組み立ては `_hooks_matching_source` / `_hook_update_targets` に切り出し、`hooks update` と共用した。
- **`--update` と `--locked`**: 計画に無かった。`sync-skills --locked --update` は終了コード `2` で拒否（lockfile が中身を固定するため）。設定の `sync.update: true` は `--locked` のときは効かない（`resolve_sync_update`）。
- **オプションの形**: `--update` / `--no-update` は `argparse.BooleanOptionalAction`（既定 `None` → 設定 `sync.update`）。`cli/arguments.py` の `_add_update_argument` / `resolve_sync_update` を skills・hooks で共用。
- **設定**: `sync: {update: bool}`。グローバル専用にはせず、`lockfile` と同じくプロジェクトの設定にも書ける。`config show` に `sync.update:` を足した。`docs/configuration.md` の「この版で足したキー」の表に 0.11.0 として追記。
- **lockfile**: 何も足していない。lockfile の自動書き直しは既存の `_after_scoped_command` がコマンドの最後に 1 回だけ行うので、段ごとに書き直されることはもともと無い。
- **`--all-projects`**: 何も足していない。スコープごとに `_command_sync` / `_command_hooks_sync` を呼ぶので、`--update` はそのまま効き、`sync.update` は各プロジェクトの設定で決まる。
- **SKILL.md**: 計画の「全部最新にしたい → `status --all-projects` → `update-skills --all-projects`」を `projects` 節に、`sync-skills --update` を `sync-skills` 節に、`hooks sync --update` を `hooks` 節に書いた。`meta.version` 1.2.17 → 1.2.18。
- **版**: 0.11.0 のまま（fleet-ops で 1 回の minor）。

## 検証

- `uv run pytest tools/skill-tools/tests`: 585 passed（`test_skills_sync.py` に 7 件、`test_hooks_sync.py` に 1 件を追加）
- `uv run ruff check` / `ruff format --check` / prettier: 問題なし
- アンブレラで `skill-tools sync-skills --update --dry-run`: 管理スキルのうち source が変わった 2 件が `would update`、他は `unchanged` と出ることを確認（適用はしていない）

## 完了記録

- 完了範囲: Step1（`status`）・Step2（`--all-projects`）・Step3（`sync-skills --update` / `hooks sync --update`・`sync.update`）の全ステップ。
- 検証: 上記「検証」のとおり（skill-tools のテスト 585 件通過）。複数プロジェクトを登録した台帳での実地確認は未実施（この端末の台帳が空）。
- 計画との差分: あり。各ステップの progress の「計画との差分」節を参照（Step3 は hooks を 1 トランザクションにしたこと、`--locked --update` の拒否）。
- 後片付け: `skill-tools-project-registry` の `blocks` が本プランを参照しているため、プランフォルダの削除は保留。
