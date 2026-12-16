# Step 3 実装メモ

## commands.md の仕分け

- 各コマンドの「何をするか・出力の列・止まる条件と終了コード・例」は、そのコマンドの `description` と `examples:`（`epilog`）へ英語で移した。例の Windows パス（`C:\src\ai`）は `<repo>`・`../other-project` に置き換えた。
- `hooks` の各動詞は docs/hooks.md に挙動の正本があるので、グループの description でそこを指し、動詞には例だけを付けた。
- 捨てた（概念 docs・内部実装に任せた）もの: manifest の保存形式の細部（docs/safety.md）、`--json` のキー一覧、ストアと project のトランザクション順序、journal の復旧順、フィードバックの旧形式の解釈の細部、`fb` の status と `rank_skill_risk.py` の違い。
- `--project-dir` の「存在するディレクトリだけ・CWD 基準」はオプションの help に足した。

## 生成器

- `skill_tools/cli/help_doc.py`。`COLUMNS=100`・`NO_COLOR=1` を立て、`FORCE_COLOR`/`PYTHON_COLORS` を外した状態で `build_parser(prog="skill-tools")` をたどる。見出しはトップ・グループが `##`、動詞が `###`（`skill-tools skills install` → アンカー `#skill-tools-skills-install`）。
- 引数 help の折り返しも `_split_lines` で `break_on_hyphens=False` にした（`ai-tools.yaml` が `ai-` で切れていた）。
- 生成物の先頭の注記の版は、生成時の作業ツリーの `pyproject.toml`（このコミットでは 0.18.1。コミット時の自動バンプで 1 つずれ得る。Step4 で解消）。
- 初回生成の前に、ディレクトリ指定の `prettier --write` が生成物まで整形してしまった。アンブレラの `.prettierignore` に足したうえで作り直した。
