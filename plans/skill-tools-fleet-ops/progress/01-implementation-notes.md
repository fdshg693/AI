# Step 1 実装メモ: `status` コマンド

## 計画との差分

- **判定の切り出し先**: プランは `cli/skills.py` / `cli/hooks.py` の判定を切り出すとしていたが、status が必要とする判定はもっと下の層にあった。
  - copy の drift: `install/manifest.py` に `copy_entry_drift(target, entry) -> (modified, missing)` を新設し、`verify_entry` はこれを呼んで例外にするだけにした（`--force` の symlink 検査は `_recorded_file_path` で従来どおり）。落とし穴の「例外文字列でなくファイル一覧を構造化して出す」はこれで満たす。
  - フックの「更新が要るか」: `hooks update` は remove+install を計画してから `old == new`（`source` を除く）で `unchanged` を判定していた。`hooks/install.py` に `expected_hook_entry(source, target, config, global_scope, home)` を新設し、登録の組み立て（`build_entry` + `entry_hash`）を `_registration_entries` として `_Planner.install` と共有した。status は記録の entry と比べるだけ。
  - スキルの「更新が要るか」: `_unchanged` と同じ `bundle_file_hashes(source, bundle) == entry["files"]`。リンクの entry はストアの manifest の `files` と比べる。`skills.py` は変更していない。
  - 既存のテスト 552 件は切り出し後、変更なしで通ることを確認してから status を足した。
- **状態の値**: プランの 6 値に加え、`intact`（`--offline` で問題なし）と `interrupted`（スコープまたはリンク先のストアに journal がある）を足した。判定の順は `missing` → `drifted` → `source-mismatch` → `not-in-catalog` → `outdated` → `up-to-date`（手元の事実を先に）。
- **リンクの entry**: リンクそのもの（無い・実体に置き換わった・別の場所を指す）→ リンク先のストアの entry（journal・ディレクトリの有無・ストアの manifest の hash）→ online なら store path の対応（違えば `source-mismatch`）と設定のストアとの一致（違えば `drifted`）。ストアの判定は `(ストアのルート, store path)` ごとに 1 回だけ行い、`--all-projects` で複数のプロジェクトが同じストアの entry を指しても使い回す。ストアの manifest は lock・journal 復旧なしで読む（`link_entry_files` と同じ方針）。
- **フックの drift**: ファイルがすべて無ければ `missing`。一部が無い・hash が違う・登録ファイルのエントリが見つからない（`RegistrationDocument.remove` をメモリ上でだけ呼ぶ）ときは `drifted`。登録ファイルが JSON として読めないときも `drifted`。
- **`--all-projects` の順序と上書き**: 当初は `projects list` と同じく global を先にしていたが、Step2 の決定（global を最後、`--source` などを全体に渡さない）に合わせた。`--config` / `--source` / `--repo` / `--github-*` は終了コード `2`。`SKILL_TOOLS_CONFIG` は既存の挙動どおり全スコープに効く。
- **終了コード**: 1 スコープでは設定・source・manifest の異常はそのまま `2`/`3`/`4`。`--all-projects` では異常のあったスコープを `error` 行にして続け、最後に異常の最大の終了コードを返す（`--exit-code` の `5` より優先）。`missing` / `no-manifest` のスコープは要対応に数えない（`projects prune` の役目）。
- **台帳**: status は `touch_scope` もしない（`_after_scoped_command` を通さない）。読むだけのコマンドとして何も書かない。
- **版**: skill-tools 0.10.0 → 0.11.0（fleet-ops で 1 回の minor）。`uv.lock` も更新。

## 検証

- `uv run pytest tools/skill-tools/tests`: 566 passed（新規 `tests/test_status_cmd.py` 14 件を含む）
- `uv run ruff check` / `ruff format --check`: 問題なし
- アンブレラで `skill-tools status` を実行（読むだけ）: 実際の manifest に対して `up-to-date` / `outdated`（`(none) -> 1.1.1` など）/ フックの `outdated` と `drifted`（`.claude/settings.json Stop` の登録が変わっている）を表示。フックの `outdated` の集合は `hooks update --dry-run` の `would update` と一致した。
