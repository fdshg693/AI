---
type: Plan Step
status: implementing-done
---

# Step 1: 解析ツールの選定

> [00-overview.md](00-overview.md) の続き。

## やること

リファクタ候補を出すための解析ツールを、観点ごとに 1 つずつ選ぶ。候補ツールの現行の仕様を Web で確かめ、このリポジトリで実際に流して件数・速度・誤検知を見る。結果は Step2〜5 のプラン本文に直接反映する。このステップではコミットするコードを書かない（試行は `temp/` で行う）。

## 調査観点・キーワード

**Python（優先度: 高）**

- 複雑度: ruff の `C90`・`PLR09xx` で足りるか、`radon`（MI・CC）・`lizard`・`complexipy`（認知的複雑度）を足す価値があるか。関数単位の数値が機械可読で取れるか
- 未使用コード: `vulture`・`deadcode`・`skylos` の比較。CLI のエントリポイント（`[project.scripts]`）、pytest のフィクスチャ、FastMCP のデコレータ登録、フックのエントリなど「外から呼ばれる」ものの誤検知をどう抑えるか（whitelist の作り方）
- 重複: `pylint --enable=duplicate-code`（similarities）と `jscpd`（Python と TS を 1 本で扱える）の比較
- import 依存・循環: `import-linter`・`grimp`・`pydeps`。ワークスペースのメンバー（`pyproject.toml` の `members`）単位で、メンバー間の依存と循環を出せるか
- 型検査（`pyright`/`basedpyright`/`ty`/`mypy`）を今回の範囲に入れるか。21 万行で型注釈がそろっていない前提で、件数が多すぎてレポートの雑音にならないか

**TS/JS（優先度: 中）**

- `knip`（未使用ファイル・export・依存）、`biome lint`、`eslint` の比較。tsconfig を持つ 8 パッケージ（`site/skills-site`、`site/openrouter-site`、`site/openrouter-site/refresher`、`tools/llm/aim2`、`tools/openrouter`、`tools/browser/pwdo`、`tools/browser/pwq`、`mcps/dynamic_prompt/admin-web`）のうち、pnpm workspace に入っていないものをパッケージ内に設定ファイルを置かずに解析できるか（置くとサブモジュール側のコミットが要る）
- 複雑度を TS でも取れるか（`lizard` は TS 対応、`biome` の `noExcessiveCognitiveComplexity`）
- 範囲の決め方: tsconfig の有無ではなく「pnpm workspace のメンバー」と「それ以外」で分ける。workspace 外で tsconfig を持つのは `mcps/dynamic_prompt/admin-web` だけ。tsconfig の無い JS パッケージ（`tools/linear-cli`、`workflow/agentflow/src/agentflow/cores/cline/bridge`、`workflow/playwright-app`、`site/skills-site/api`、`site/tools-site`）と、パッケージに属さない TS/JS（`skills/plugins/*/skills/*` のスクリプト、`agent-tooling` の `adapters/kilo`）をどう扱うか

**churn・ホットスポット（優先度: 高）**

- 「変更頻度 × 複雑度」の定番の算出方法（`code-maat`、`wily`、Adam Tornhill の hotspot 手法）。期間・正規化の決め方
- サブモジュールごとに別の git 履歴を持つ構成で、ファイルごとの変更回数をどう集めるか。`maintenance/scripts/repo_git.py` の `submodule_paths` で足りるか
- サブモジュールの履歴は 2026-11-10〜12 に始まり、それ以前は同じパスでアンブレラの履歴にある。アンブレラとサブモジュールの log を境界日をまたいで合算する方法と、gitlink（ポインタ更新）の行を外す方法を確かめる

**既存資産（優先度: 低）**

- `.codegraph/` の索引から結合度（fan-in/fan-out）を取ってスコアに使えるか
- `maintenance/scripts/skill/query/rank_skill_risk.py`（スキルのリスク順位）と出力の形・考え方を揃えられるか

**共通（優先度: 高）**

- 各ツールが Junction・gitignore をどう扱うか。ファイル一覧を引数（または一覧ファイル）で渡せるか（Step2 の「`git ls-files` で列挙」に合うか）
- Windows（PowerShell の `just`）と WSL の両方で動くか。Node 製ツールは root `package.json` の devDependencies で固定するか `pnpm dlx` にするか
- 全体の実行時間（目安: 手元で数分以内）

## 調査結果

2026-12-17 に実測（Python 1,040 本・TS/JS 255 本、生成物除外後）。全ツール合わせて 30 秒以内で回る。

| 観点                                | 採用                                                                          | 見送り                   | 要点                                                                                                                                           |
| ----------------------------------- | ----------------------------------------------------------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Python のルール指摘                 | ruff 0.16（`C90`・`PLR091x`・`B`・`SIM`・`PERF`、preview なし）               | —                        | 0.3 秒。C901 198 件。UP・ARG・FURB・preview ルールは雑音が多いので入れない                                                                     |
| 関数単位の複雑度（Python・TS 共通） | lizard 1.26（`-Ecognitive --csv -f <一覧>`）                                  | complexipy・radon・biome | 全関数の CCN・NLOC・認知的複雑度を同じ CSV で出す。認知的複雑度は complexipy と 97.7% 一致。TS は約半数が `(anonymous)` なので行番号で特定する |
| 未使用コード（Python）              | vulture 2.16（Python API、信頼度 60、ignore_names/decorators）                | deadcode・skylos         | 173 件 → 除外設定で 121 件。全ファイルを 1 回で渡す必要があるので Python API で呼ぶ（argv 長制限）                                             |
| 重複（Python・TS 共通）             | jscpd 5.4（min-tokens 100、設定ファイルの `path` 配列で絶対パス）             | pylint duplicate-code    | 4 秒で 220 clones。pylint はファイルを特定できない。tests・plans・templates・スキル間の意図的コピー（約 100 件）は別枠                         |
| import 依存（Python）               | grimp（ルートの `.venv` に入ったメンバーを import 名で）                      | import-linter・pydeps    | メンバー間依存は 3 本だけで循環は起きない。パッケージ内の循環を出す（skill_tools 1・memo 13）                                                  |
| 型検査                              | 範囲外                                                                        | ty・pyright              | ty で 1,581 件、多くが注釈の未整備と `sys.path` 由来                                                                                           |
| 未使用 export・依存（TS/JS）        | knip 6.56（外部設定 `-c`。ワークスペースはルートモード、`admin-web` は `-D`） | eslint                   | 調整後 exports 33・types 11・devDeps 2、ほぼ本物。ルーズなスクリプトは対象外                                                                   |
| churn                               | アンブレラ＋各サブモジュールの `git log --numstat -M` をパスで合算            | code-maat・wily          | 履歴は全リポジトリとも 2026-11-10 の import から。一括コミットは `rank_skill_risk.is_bulk_commit` の基準で外す。最大 14 回                     |
| 既存資産                            | `rank_skill_risk.py` の出力形（スコア＋根拠）                                 | codegraph                | codegraph はローカル索引で再現性が無い                                                                                                         |

- Node 製（jscpd・knip）はルートの `package.json` の devDependencies で版を固定する（`pnpm dlx` は pnpm 11 が `pnpm-workspace.yaml` に書き込もうとすることがある）。Python 製（lizard・vulture・grimp）は `analysis` dependency group。
- Windows のコマンドライン上限（約 32K 文字）を Python＋TS の一覧（82KB）が超えるので、一覧はファイルか API で渡す。
- 参照: https://github.com/adamtornhill/code-maat 、https://github.com/jendrikseipp/vulture 、https://grimp.readthedocs.io/en/stable/usage.html 、https://docs.astral.sh/ruff/rules/complex-structure/

> 上記は要約。ツールごとの件数・誤検知の例・見送った理由は [progress/01-research-results.md](progress/01-research-results.md)。Step2〜5 の本文は調査結果で更新済み。

## 実行中に判明した変更

- 2026-12-17: churn の前提（サブモジュール分離前の履歴がアンブレラにある）が誤りで、全履歴が 2026-11-10 から。Step5 の履歴合算・期間の記述を直した。関数単位の複雑度を lizard 1 本にし、重複（jscpd）を Step3 で TS ごと扱うよう Step3・4 の分担を変えた。

## 進め方

- **実行主体**: Web 調査はメインエージェントが `web-lookup` スキルで行う。候補ツールの試行（`temp/` に入れて件数と実行時間を見る）は観点ごとにサブエージェントへ委任してよい。採否はメインが決める。
- **TODO化**: 観点の 4 グループ（Python・TS/JS・churn・共通）をそれぞれ 1 項目にする。結果で Step2〜5 の本文（触るファイル・決定事項）を更新してから完了にする。
