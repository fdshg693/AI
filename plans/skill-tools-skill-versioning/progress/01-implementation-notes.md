# Step 1 実装メモ: `meta.version` をカタログで読み、manifest に記録する

## 計画との差分

- **表示の書式**: プランの例（`installed alpha 1.2.0`）ではなく、既存の TSV 出力の列を一切動かさず、パスの列の直後（`(link -> ...)`・`(shared: ...)` の前）に版の列を 1 つ足した。版が無いスキルは列を足さないので、`meta.version` の無い source では出力が従来と完全に同じ。`update` は `1.0.0 -> 1.1.0` / `1.1.0 (content changed, version not bumped)` / `(none) -> 1.1.0`、`unchanged` は今の版。`installed-skills` の TSV は末尾に `version` 列（無ければ `(none)`）。
- **版を持たせる型**: `SkillBundle.version`（既定 `None`）に置き、`SkillRecord.version` はその委譲プロパティ。installer・store は bundle しか受け取らないため。
- **リンク entry の版**: プロジェクトの entry には「カタログの版」ではなく「リンク先のストアの entry が記録している版」を入れる（`install_links` で bundle の version をストアの entry の値に差し替える）。既存のストアの entry を再利用するとき（refresh しない）、中身はカタログより古いことがあるため。
- **既知の制限**: 他プロジェクトの `update-skills` や `store update` がストアを更新すると、同じストアを指す他プロジェクトの manifest の版は古いまま。そのプロジェクトで次に `update-skills` を実行すると（ストアは `unchanged` 扱い）版が書き足される。`docs/commands.md` に記載。fleet-ops の `--all-projects` で解消しうる。
- **manifest だけを書く経路**: `installer.record_entry_versions(_locked)` を新設。プロジェクト lock を取り、中断 journal を回復してから manifest だけを atomic に置き換える（ファイル操作が無いので journal は不要）。ストアは同じ lock を使うので、`Store.ensure` の中では `_locked` 版を使う。`update-skills` で copy の版を書き足すのは `execute_install` の後（`managed_entries` の一致検査を壊さないため）。
- **`Store.ensure` の版の書き足し**: refresh しない既存の entry でも、ファイルの hash が source のバンドルと一致するときだけ、版を書き足す。
- **テスト**: プランの `test_cli.py` / `test_source_catalog.py` への追記ではなく、`tests/test_skill_versions.py` を新設（カタログ・copy・link を 1 か所に）。既存テストは schema 3 → 4 の期待値と、`installed-skills` の列の変化だけ直した。
- **追加で更新したファイル**: `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（`update-skills` の出力を説明している箇所に 1 行。`meta.version` 1.2.16 → 1.2.17）と `uv.lock`（skill-tools 0.10.0）。skill-tools の版は 0.9.0（project-registry で上がっていた）→ 0.10.0。

## 検証

- `uv run pytest tools/skill-tools/tests`: 535 passed（新規 11 件を含む）
- `uv run ruff check` / `ruff format --check`: 問題なし
