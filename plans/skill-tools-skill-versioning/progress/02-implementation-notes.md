# Step 2 実装メモ: コミットできる lockfile と `sync-skills --locked`

## 計画との差分

- **lockfile の項目**: プランの項目（canonical ID・bundle 名・target・方式・source・commit・版・hash）に、project 相対の `installPath`（フックは `installDir`）を足した。同じスキルを複数 target に入れたときの識別子で、マシンに依存しない。`hash` は `sha256:<hex>` 形式。
- **`sync-skills --locked` の検査範囲**: プランの「source から作ったバンドルの hash が一致しない」に加えて、次でも止める。`install_skills` にあって lockfile に無い（`not in lockfile`）／lockfile にあって `install_skills` に無い（`no longer wanted`）／sync がそのまま残す管理済みスキルの hash が lockfile と違う（`installed differs`）。sync は管理済みスキルを更新しないので、これを検査しないと「--locked が成功したのに lockfile どおりでない」状態になるため。lockfile が無いときも終了コード `4`。
- **自動書き出しの場所**: 各コマンドではなく `cli/__init__.py` の `run()` で、scoped なコマンドの成功後にまとめて行う（`cli/lock_cmd.py` の `auto_write_lockfile`）。`remove-skills` / `hooks remove` は runtime 引数を持たないので、設定はプロジェクトの `skill-tools.yaml`（またはグローバル）から読む。設定が読めないときも警告だけ。`sync-skills --locked` の後は書かない。
- **lockfile の書き込み**: 中身が同じなら書き換えない（`lock` は `unchanged` と出す）。project lock を取って manifest を読み、同じ lock の中で書く。ストアの manifest は lock を取らずに読むだけ（store と project の lock を同時に持たない規約を守る）。
- **`config show`** に `lockfile:` 行を足した。
- **`installed-skills --check-lock` の出力**: `not installed` / `not in lockfile` / `differs`（`field: locked -> installed`）を標準出力に出し、終了コード `4`。一致なら `ok<TAB><path>`。
- **アンブレラに lockfile をコミットするか**: コミットしない。アンブレラの `skill-tools.yaml` は gitignore した端末ごとのコピーで、`lockfile` も既定オフのままにする（`skill-tools.lock` は作られない）。
- **Step1 の取りこぼし**: `maintenance/docs/skill-tools-contract.md` への `meta.version` の追記（Step1 のルール更新ポイント）が未実施だったので、この時に追記した。
- **版**: skill-tools は Step1 の 0.10.0 のまま（同じリリースに含める）。`skill-tools-cli` SKILL.md も Step1 の 1.2.17 のまま（HEAD からは 1 つ上がっている）。

## 検証

- `uv run pytest tools/skill-tools/tests`: 552 passed（新規 `tests/test_lockfile.py` 17 件を含む）
- `uv run ruff check` / `ruff format --check`: 問題なし
