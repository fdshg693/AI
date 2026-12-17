# Step1 調査: 詳細結果メモ

> [../01-research-tools.md](../01-research-tools.md) の実行で得られた詳細。プラン本体の「調査結果」節には要約だけを置き、Step2〜5 の本文は調査結果で更新済み。後続の実装者はこのファイルを読み直さなくてよい（数値の根拠や見送ったツールの理由が要るときの参照元）。

## 実測の条件

- 2026-12-17、WSL2 Ubuntu 24.04。試行は `temp/sa-trial/`（gitignore 済み）で行い、追跡ファイルは変えていない。
- 対象: `git ls-files -z --recurse-submodules` の 3,354 ファイルから、`agent-compat/hooks/agent-tooling/agent_tooling/hooks/generated/` を除いた次の集合。
  - Python 1,040 本（約 18.5 万行）。内訳: tools 348、workflow 170、skills 147、agent-compat 144、mcps 95、maintenance 86、templates 36、infra 10、plans 3、ルート 1
  - TS/JS 255 本（うち `.astro` 10 本、`.vue` 0 本）
- 実行時間は手元の 1 回の実測値（キャッシュ済み。`uvx` の初回ダウンロードは含まない）。

## Python

### 複雑度

| ツール     | 版     | コマンド                                                                                 | 時間            | 結果                                                         |
| ---------- | ------ | ---------------------------------------------------------------------------------------- | --------------- | ------------------------------------------------------------ |
| ruff       | 0.16.2 | `ruff check --config <analysis.toml> --preview --output-format json --exit-zero <files>` | 0.3 秒          | 下記ルールで 2,063 件（`--preview` 無しで 1,817 件）         |
| radon      | 6.0.1  | `radon cc -j -n C` / `radon mi -j`                                                       | 2.9 秒 / 7.2 秒 | CC ランク C 以上 656 件、MI ランク B/C 69 ファイル           |
| complexipy | 9.0.0  | `complexipy --output-format json --output <f> -q --isolated <files>`                     | 0.3 秒          | 全 9,251 関数の認知的複雑度。15 超 360 件                    |
| lizard     | 1.26.1 | `lizard -Ecognitive --csv -f <list>`                                                     | 4.1 秒          | 全 9,687 関数の CCN・NLOC・認知的複雑度。認知的 15 超 342 件 |

- lizard の認知的複雑度は complexipy と 8,653 関数で突き合わせて 97.7% が一致（平均絶対差 0.10）。上位の関数も同じ並び（例: `agent-logs/adapters/cline.py` の `iter_sessions` 76/77）。TS も同じ CSV で出せるので、関数単位の数値は lizard 1 本にする。complexipy・radon は採らない。
- lizard の CSV の列: NLOC, CCN, token, PARAM, length, location, file, function, long_name, start, end, cognitive（`-Ecognitive` で末尾に追加）。
- ruff で試したルール（`extend-select`）と件数の上位: ARG001 271、UP017 210、C901 198、PLR0913 166、ARG005 161、PLR0912 113、PLW0717 93（preview）、PLW1510 82、PLR0917 60（preview）、PERF401 56、PLR0915 51、PLR0911 50、FURB113 49、F822 47、B904 42、SIM105 33。
  - C901 198 件の分布: tools 57、agent-compat 36、skills 32、templates 25、workflow 21、maintenance 15、infra 6、mcps 5、plans 1。generated を除く前の 241 件から 43 件減ったのは事前の見積もりどおり。
  - UP017（`datetime.UTC`）・UP035 などの UP 系は書式の近代化で、リファクタ候補としては雑音。
  - ARG005（lambda の未使用引数）161 件はコールバックの署名合わせがほとんどで雑音。ARG001 も pytest のフィクスチャ引数・フックの署名合わせが多い。
  - F822 47 件は `tools/skill-tools/skill_tools/hooks/__init__.py` などの遅延 import（`__getattr__`）で `__all__` に載せた名前。preview の挙動で誤検知。
  - FURB・PLW は preview 込みで件数が多く、リファクタの優先度付けにはあまり効かない。

### 未使用コード

| ツール   | 版     | 時間                  | 結果                                                                                                         |
| -------- | ------ | --------------------- | ------------------------------------------------------------------------------------------------------------ |
| vulture  | 2.16   | 3.8〜4.0 秒           | `--min-confidence 60` で 173 件（tests 55）、80 で 20 件                                                     |
| deadcode | 2.7.0  | 12.8 秒               | 321 件（DC12 コメントアウト 46 件は ruff ERA001 と重複）                                                     |
| skylos   | 5.12.2 | `tools/` だけで 70 秒 | 依存 75 パッケージ。セキュリティ・クラウド連携・フック導入まで含む製品で、ファイル一覧を渡す使い方に向かない |

- vulture 60% の内訳: unused function 67、variable 49、method 32、attribute 19、property 3、class 2、import 1。
- 典型的な誤検知:
  - pytest のフィクスチャ引数（`clean_hook_env`・`clean_tables`。100% と判定される）、`pytest_ignore_collect` などのフック
  - FastMCP のデコレータで登録される関数（`mcps/*/tools/*.py` の `get_instruction`・`switch_user` など）
  - 標準ライブラリの上書き（`HTMLParser.handle_starttag`、`BaseHTTPRequestHandler.do_GET`/`log_message`、`yaml` の `ignore_aliases`）
  - `plans/*/rough/` の実験スクリプト（`case_*` を名前で呼ぶ）
- Python API（`vulture.Vulture(ignore_names=..., ignore_decorators=...).scavenge(paths)` → `get_unused_code(min_confidence=60)`）で、`ignore_names=['do_*','handle_*','log_message','pytest_*','visit_*']`・`ignore_decorators=['@mcp.tool','@*.tool','@pytest.fixture','@app.*','@*.command']` を渡すと 121 件（tests 26）に減った。
- vulture は全ファイルを 1 回の呼び出しで渡さないとファイルをまたいだ使用を数えられない。分割して渡すと誤検知が増えるので、Windows の argv 長制限を避けるには CLI ではなく Python API で呼ぶ。

### 重複

| ツール                   | 版    | 時間                                       | 結果                                                                                                                                                      |
| ------------------------ | ----- | ------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| pylint（duplicate-code） | 4.2.0 | 27 秒                                      | `--min-similarity-lines=8` で R0801 230 件。メッセージにはモジュール名（`==vaultlib:[23:472]`）しか無く、同名モジュールが複数あるとファイルを特定できない |
| jscpd                    | 5.4.3 | min-tokens 50: 7.2 秒・330MB / 100: 4.2 秒 | 下記（Python と TS を 1 回で扱える）                                                                                                                      |

- jscpd min-tokens 50: 705 clones（Python 639、TS 49、JS 11、tsx 4、html 2）。雑音は tests 189、同一ファイル内 40、plans・references 26、templates 21。
- jscpd min-tokens 100: 220 clones（Python 209、TS 10、JS 1）。雑音は plans・references 21、tests 15、templates 12、同一ファイル内 5。
  - 最大の雑音源はスキル間の意図的なコピー（`skills/plugins/topics`・`ai-tools-knowledge`・`cc-knowledge` の `fetch_doc_page.py`、`download_*` など）で約 100 件。
  - 有益だった例: `tools/browser/pwdo`↔`pwq` の config（229 行）・passthrough・parse・pricing、kilo アダプタの `nested_agents_md`↔`scoped_rules`。
- パスは位置引数でも渡せるが、設定ファイルの `path` 配列で渡すと argv 長制限を避けられる。`path` は絶対パスで書く（相対パスは設定ファイルの場所から解かれ、エラーになる）。

### import 依存

- ワークスペースのメンバー 26 個のうち、ほかのメンバーへの依存（`[tool.uv.sources]` の `workspace = true`）を持つのは `workflow/issue-to-pr`→`claude-docker`（path 依存、メンバー外）と `tools/llm/my-agents`→`mslearn-cli`・`tav-cli` だけ。メンバー間に循環は構造上起きない。
- grimp（`uv run --with grimp`、ルートの `.venv` に入っている各メンバーの import 名で `grimp.build_graph`）: 6 パッケージで計 1 秒。直接 import の両端が相互に到達できる組を数えた結果、`skill_tools` 1 組（`install.policy`↔`source`）、`memo` 13 組（`infra.database`↔`migrations.*`）、他は 0。
- import-linter は grimp の上に契約（layers・forbidden）を書く道具。今は契約が無いので grimp を直接使う。pydeps は可視化用で、指摘の一覧には向かない。

### 型検査

- ty 1.4.0: 0.7 秒で 1,581 件。invalid-argument-type 925、not-subscriptable 202、missing-attribute 114、missing-union-attribute 112、import-not-found 101（`sys.path` を足してから import するスクリプト）。件数が多く、リファクタ候補というより型注釈の未整備を示すだけなので、今回の範囲に入れない。

## TS/JS（サブエージェントに委任した試行）

設定ファイルはすべて `temp/sa-trial/ts/` に置き、パッケージ内には何も作っていない。`pnpm install` もしていない。

- knip 6.56.2（`pnpm dlx knip@6.56.2 -c <絶対パス> --no-progress --no-exit-code --reporter json`）
  - ルートからのワークスペースモード（`pnpm-workspace.yaml` の 12 メンバー）: 2.5 秒。素の設定で unused files 88・exports 38・types 11・devDeps 3。files 88 件の大半は誤検知（ワークスペース外の admin-web 57 本、ルーズなスキルスクリプトと kilo アダプタ、generated、skills-site の `api/`）。
  - 外部の設定（`ignore: **/generated/**`、ルートの entry/project を空、ルートの devDependencies を無視、skills-site の entry を `scripts/*.{mjs,cjs}` と `tests/**/*.test.mjs`、`site/skills-site/api` の entry を `src/functions/*.js`）で files 0・exports 33・types 11・devDeps 2。残りはほぼ本物（内部でしか使わない export、pwq/pwdo の `tsx` 未使用）。aim2 の `providers/*` の default export は判断が要る。
  - ワークスペース外（`mcps/dynamic_prompt/admin-web`、node_modules 無し）: `-D` で 3.2 秒。exports 4・types 4・binaries 1（`next`、未インストールによる誤検知）。
  - ファイル一覧は渡せない（entry/project の glob）。`.gitignore` を尊重し node_modules は辿らない。`.astro` は astro プラグインが自動で有効になる。
  - pnpm 11 が dlx 実行時に「Added 1 entry to minimumReleaseAgeExclude in pnpm-workspace.yaml」と表示した（git の差分は出なかった）。
- biome 2.6.11（`noExcessiveCognitiveComplexity` 15・`noExcessiveLinesPerFunction` 80 だけ）: ファイル一覧で 1.2 秒、43 件・24 件。閾値を超えた関数しか出さないので、全関数の数値が要るスコアには使えない。lizard で足りるので採らない。
- lizard（TS）: 1.25 秒、2,090 関数、CCN 15 以上 29 件（最大は aim2 の `normalizeError` 56）。関数名の約半数（1,064 件）が `(anonymous)`（アロー関数）なので、行番号で特定する。`.astro` は言語一覧に無いが 4 ファイルの関数を出した。
- eslint: knip・lizard・jscpd で足り、不要。
- 除外が要るもの: `.claude/workflows/*.js`（Workflow スクリプト。トップレベル `return` で biome が構文エラー）。

## churn

- 履歴: アンブレラも 9 つのサブモジュールも 2026-11-10 の「chore(repo): import existing working tree as initial commit」から始まる。それより前の履歴はどこにも無い。プラン初版の「サブモジュールの履歴より前はアンブレラにある」は、アンブレラの最初の 2 日（サブモジュールへの分離前）だけが当てはまる。
- 合算の試作（`git -c core.quotePath=false log --no-merges --numstat -M` をアンブレラと各サブモジュールで取り、サブモジュール側のパスに接頭辞を付けて足す）: 3.7 秒、962 コミット。分離前のアンブレラのパスと分離後のサブモジュールのパスは同じなので、パスで足すだけで合算できる。
- 1 コミットの変更ファイル数: 中央値 4、95 パーセンタイル 37、最大 1,696。100 を超えるコミットは 21 件（アンブレラ 9、各サブモジュールの import など）。
- アンブレラの gitlink の行（`1 1 tools` のようにサブモジュールのパスそのもの）が 387 行。サブモジュールのパスと一致する行を捨てれば外せる。直近の `chore(repo)` は 482 件中 222 件で、ほとんどがポインタ更新（gitlink の行を捨てれば影響しない）。
- 変更回数の最大は 14（`tools/skill-tools/skill_tools/cli/__init__.py`）。Python 1,040 本のうち変更が 1 回以上あるのは 551 本。
- 既存の `maintenance/scripts/skill/query/rank_skill_risk.py` は `is_bulk_commit`（件名が `refactor(repo)`・`chore(repo): import` で始まるか、変更ファイル数が 100 超）で一括コミットを外している。同じ基準を使える。
- ホットスポットの考え方（Adam Tornhill、code-maat の README）: 変更頻度（revisions）とコードの大きさ・複雑さを掛け合わせ、両方が高いファイルから手を付ける。参照: https://github.com/adamtornhill/code-maat

## 既存資産

- codegraph: `codegraph` CLI は入っているが、`.codegraph/` は gitignore のローカル索引で、端末ごとに有無・鮮度が違う。スコアの入力にすると再現性が落ちるので使わない。fan-in の代わりは grimp の import グラフで足りる。
- `rank_skill_risk.py`: 出力は「スコア＋根拠の内訳」をテーブルと `--json` で出す形。レポートもこの形（スコアの根拠を並べる）に揃える。

## 共通

- Junction・gitignore: ruff・lizard・vulture（API）・jscpd（`path` 配列）・grimp は対象を明示して渡せるので、`git ls-files` の一覧で Junction と生成コピーを外せる。knip だけは glob 指定で、`.gitignore` と node_modules を自分で外す（Junction の扱いは未確認。ワークスペースのメンバーには Junction が無い）。
- Windows: コマンドラインの上限は約 32K 文字。TS の一覧（12KB）は収まるが、Python＋TS の一覧（82KB）は収まらない。lizard は `-f`、jscpd は設定ファイル、vulture・grimp は Python API、ruff は分割で渡す。biome・knip はネイティブバイナリ／Node で問題なし。
- 全体の実行時間の見込み: ruff 0.3 秒＋lizard 5 秒＋vulture 4 秒＋jscpd 4 秒＋grimp 1 秒＋knip 6 秒＋churn 4 秒で、30 秒以内。

## 参照した URL

- https://github.com/adamtornhill/code-maat
- https://github.com/jendrikseipp/vulture
- https://github.com/rohaquinlop/complexipy
- https://grimp.readthedocs.io/en/stable/usage.html
- https://docs.astral.sh/ruff/rules/complex-structure/
