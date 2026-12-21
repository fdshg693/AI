# Step 1 実装メモ

## events の互換性

- `skill_tools/projects/events.py` の `Event.validate` は `operation not in OPERATIONS` で `EventsError` を出す。`read_events`（厳格）はその行で例外を上げ、`projects` 系のコマンドが止まる。`read_events_lenient`（`projects report`）は数えずに飛ばすだけ。
- events は利用者ごとに 1 つの共有ファイルなので、同じ端末に古い skill-tools が残っていると `upstream` を 1 行書いただけで古い版の `projects` が壊れる。既存の operation（`update` など）の detail で区別する案は、Event に detail のフィールドが無く、`report.py` の集計（`COUNTED_OPERATIONS` に `update` がある）にも数えられてしまうので採らなかった。
- 結論: `upstream` は events にも telemetry にも書かない。実行は run log（`logs/`）に残る。テスト `test_upstream_is_not_an_event` で固定。

## 実装中の判断

- 書き込み・manifest の付け直しは、計画から書き込みまでを 1 回のプロジェクトロック（`_project_install_lock`）の中で行う。`_managed_entries` は自分でロックを取るので使わず、ロックの中で `recover_transaction` → `load_project_manifest` → `_select_managed_entries` を直接呼ぶ（同じプロセスで 2 回ロックを取ると flock が待ち続けるため）。
- manifest の書き込みも退避・復元の範囲に入れた（`apply_upstream` の `record` コールバック）。manifest の書き込みに失敗したときも source を元に戻す（`test_failed_write_restores_the_source`）。
- `--include-new` で source の `.gitignore` に当たるファイルを外す判定は `git check-ignore --no-index --stdin -z`。`-z` はパスを引数で渡すと使えない（`fatal: -z only makes sense with --stdin`）ので標準入力で渡す。git が無い・リポジトリでないときは何も ignore しない扱い。
- `include:` で入ったファイルの判定は「`policy.included(rel)` が真で、かつ git の一覧に無いか、`include:` を除いたポリシーでは除外される」もの。git が無いテスト環境（os.walk のフォールバック）でも `.env` を判定できるよう、後者の条件を入れた。
- `--include-deleted` でも `SKILL.md` の削除は衝突にする（source のスキルが catalog から消えるため）。source 側でも既に消えているファイルは、manifest の記録を外すだけ（`same`）。

## 完了記録

- 完了範囲: Step 1 の「やること」の判定表すべてと、`--dry-run`・`--force`・`--include-new`・`--include-deleted`・`--global`・`--all`、終了コード（2: catalog に無い・指定の誤り、3: 別の source・GitHub source、4: 衝突・配置先が無い・link 方式）、書いたファイルの git リポジトリの案内、open の FB の案内。版 0.24.0 と CHANGELOG。
- 検証: `uv run pytest tools/skill-tools/tests`（新規 `test_upstream.py` 25 件を含め全件成功）、`uv run ruff check tools/skill-tools`、一時ディレクトリの git source での手動実行（`--dry-run` の表示、`--include-new` での追加、git リポジトリの案内）。
- 計画との差分: events に書かない（上記）。link 方式・配置先が無い・別 source の entry を `--all` では飛ばす。いずれも [01-upstream-copy-entries.md](../01-upstream-copy-entries.md) の「実行中に判明した変更」に反映済み。
