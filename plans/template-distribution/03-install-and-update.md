---
type: Plan Step
status: implementing-done
---

# Step 3: skill-tools で導入・更新する

## やること

`templates` グループに書き込み系の動詞を足し、`status` に組み込む。更新は、衝突しないファイルをすべて取り込み、衝突だけを利用者に見せて選ばせる。

| コマンド                                                           | 動作                                                                                                                           |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------ |
| `templates install <name> [--to DIR] [解決オプション] [--dry-run]` | 種類に従って置き、lock に記録し、`after_install` を表示する。`includes` も一緒に入れる。手でコピー済みの場所にもそのまま使える |
| `templates installed [--json]`                                     | lock の内容（名前・版・場所・未解決の衝突）                                                                                    |
| `templates update [<name>] [--major] [解決オプション] [--dry-run]` | 新版を取り込み、間の CHANGELOG と衝突を表示する。major は `--major` が無ければ見送り、「導入先の作業」だけ見せる               |
| `templates diff <name> [PATH...]`                                  | 手元と上流の現行版の差分を出す。何も変えない                                                                                   |
| `templates remove <name>`                                          | 記録どおりの `managed` のファイルと lock の記録を消す。`sectioned`・`seed`・手を入れたファイル・成果物は残す                   |
| `status`                                                           | テンプレートの状態も出す                                                                                                       |

解決オプション（`PATH` はプロジェクトのルート相対。繰り返し可）:

| オプション                       | 意味                                                                                                     |
| -------------------------------- | -------------------------------------------------------------------------------------------------------- |
| `--theirs PATH` / `--theirs-all` | 手元の変更を捨てて上流の形で上書きする                                                                   |
| `--ours PATH`                    | 今回は手元を残す。次に上流のそのファイルが変わったら、また衝突として知らせる。手で統合し終えた印にも使う |
| `--local PATH`                   | 以後ずっと導入先のものとして扱い、上流が変わっても衝突にしない（消したファイルにも使える）               |

`status` だけが `--all-projects` に対応する。`templates` の各コマンドは 1 プロジェクトずつ扱う（更新のたびに CHANGELOG と衝突を読む必要があるため）。

`<name>` が 2 か所に入っているときは `--to` で選ぶ（plans 単独と threads の中の plans など）。

### 取り込みの判定

ファイルごとに「lock に記録した前回の上流」「手元」「新しい上流」を hash で比べる。`sectioned` は境界の見出しより前だけを比べ、見出し以降の書き足しは常に残す。

| 手元                                                    | 上流                         | 結果                                   |
| ------------------------------------------------------- | ---------------------------- | -------------------------------------- |
| 変更なし                                                | 変更あり・削除               | 上流に合わせる                         |
| 変更あり・削除                                          | 変更なし                     | 手元のまま残す                         |
| 新しい上流と同じ内容                                    | —                            | 取り込み済みとして記録する             |
| 変更あり・削除                                          | 変更あり・削除（内容が違う） | **衝突**                               |
| 上流が新しく足したパスに、別の内容のファイルがある      | 追加                         | **衝突**                               |
| テンプレートに無いファイル（`plans/{plan-name}/` など） | —                            | 見ない。何個あっても取り込みを妨げない |

衝突したファイルは変えず、ほかのファイルは取り込む。最後に衝突の一覧と、ファイルごとの差分の箇所（unified diff。手元の行番号付き）、選べるオプションを表示し、終了コード `4` で終わる。未解決の衝突は lock に残り、同じ `update` に解決オプションを付ければ続きから片付く。

### `skill-tools.templates.lock` に書くもの

導入ごとに、テンプレート名・版・導入先・source（`skill-tools.lock` と同じ形。local は `type` だけで絶対パスを書かない）・`managed` のファイルごとの上流の hash・`sectioned` の見出しより前の上流の hash・`seed` の元の hash・`local` のパス一覧・未解決の衝突のパス一覧・（`includes` で入ったものは）親のテンプレート名。並びは導入先 → 名前の順。

衝突が残っているファイルの hash は前回の上流のまま進めない。初めての導入で前回が無いときは空にする。

### `includes` の扱い（threads と plans）

- `update` / `remove` を親に対して行うと、親が入れた子も一緒に扱う。子だけの `update` もできる。子だけの `remove` は止め、親の名前を示す。
- `install` のとき、子の導入先に同じテンプレートの記録がすでにあれば、ファイルは置かず親の名前だけを記録する。
- 単独の `plans/` を `threads/planning` へ `git mv` したあとは、`install plans --to threads/planning` で記録を付け替える。旧い導入先にテンプレートのファイルが 1 つも残っていないときだけ、旧い記録の hash を引き継いで移す。その後に `install threads` を実行する。

## 読むべきファイル・実行推奨Grep

**書き込みの土台を再利用するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/install/transaction.py`（`execute_file_transaction`） — ファイル単位の変更をまとめて適用・復旧する。manifest は元の内容のまま渡し、lock は変更ファイルの 1 つとして入れる
- 読む: `tools/skill-tools/skill_tools/hooks/install.py`（`apply_hook_changes`・`_Planner`） — lock の取得 → 復旧 → 計画 → 適用の順、更新を 1 行にまとめる表示
- 読む: `tools/skill-tools/docs/safety.md` — 終了コードと journal の規約

**状態表示とスコープに合わせるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/status_cmd.py` — manifest が空なら早期に戻る箇所（lock だけがある clone 直後でも表示する必要がある）
- 読む: `tools/skill-tools/skill_tools/cli/__init__.py`（`_SCOPED_COMMANDS`）・`cli/recording.py`（`touch_scope`） — スコープの解決と台帳への登録
- 読む: `tools/skill-tools/skill_tools/projects/fleet.py`・`cli/projects_cmd.py` — manifest の有無だけで `no-manifest` と判定し、`prune` の対象にしている箇所
- 読む: `tools/skill-tools/skill_tools/install/lockfile.py` — source の書き方と YAML の書き出し

**衝突を避けるため（優先度: 中）**

- Grep: `hook_file_paths|installPath` — テンプレートのファイルがスキル・フックの管理領域と重ならないかの検査を足す場所

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/templates/lock.py` — lock の読み書きと検証
- `tools/skill-tools/skill_tools/templates/merge.py` — 上の判定表と、差分の箇所の作成（ディスクに触れない純粋な関数）
- `tools/skill-tools/skill_tools/templates/install.py` — 計画と適用
- `tools/skill-tools/docs/templates.md`
- `tools/skill-tools/tests/test_templates_{lock,merge,install,update}.py`

### 変更

- `tools/skill-tools/skill_tools/cli/templates_cmd.py`・`cli/__init__.py` — 動詞の追加
- `tools/skill-tools/skill_tools/cli/status_cmd.py` — `template` の状態。手元だけの変更は `customized`（要対応に数えない）、未解決の衝突は `conflict`（要対応）
- `tools/skill-tools/skill_tools/projects/fleet.py`・`cli/projects_cmd.py`・`cli/recording.py` — lock だけのプロジェクトを管理中とみなす（`list` の件数、`scan`、`status --all-projects`、台帳への登録）。`prune` で消さない。`projects/report.py` がそうしたプロジェクトで失敗しないことも確かめる（件数の集計は Step 6）
- `tools/skill-tools/skill_tools/install/transaction.py` — 「managed hook」と決め打ちの文言を一般化
- `tools/skill-tools/docs/{safety,projects}.md`・`docs/cli-reference.md`（生成物）・`README.md`・`AGENTS.md`・`CHANGELOG.md`・`pyproject.toml`（マイナー）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` と参照先 — テンプレートの導入・更新・衝突の片付け方
- `index search` の案内（`cli/index_cmd.py` の説明、`docs/index-and-search.md` の表の「導入」列、上のスキル） — Step 2 では「導入コマンドはまだ無い」と書いてあるので、`templates install <canonicalId>` に直す
- `maintenance/docs/skill-tools-contract.md` — 目的の表にテンプレートを足す

## 決定事項・注意点／落とし穴

| 決定                                                                                        | 理由                                                                                                                       |
| ------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| 衝突しないファイルは、衝突があっても取り込む                                                | 1 つの書き換えで更新全体を止めない                                                                                         |
| 取り込みはファイル単位で決め、同じファイルの中の行単位の自動マージはしない                  | 前回の上流の本文が要るが、lock には hash しか無い。local source では過去の版も取り出せない。差分の箇所を見せて利用者が選ぶ |
| 手元の変更を捨てるのは `--theirs` / `--theirs-all` を付けたときだけ。その前に差分を表示する | 既定で利用者の変更を失わない                                                                                               |
| 手動コピーの登録に専用コマンド（`adopt`）を作らず、`install` で扱う                         | 一致するファイルは記録し、足りないファイルは置き、違うファイルは衝突として見せれば足りる。版を推測する必要も無い           |
| `sectioned` に境界の見出しが無い、または複数あるときは、ファイル全体を衝突にする            | どこからが書き足しか分からない。見出しを足すか `--ours` / `--local` を案内し、`--theirs` では全文が置き換わると明示する    |
| 新版で増えた `seed` は、更新では置かず名前だけ知らせる                                      | 利用者が消したサンプルや、題材に合わせて改名したファイルと区別できない                                                     |
| 同じ版で中身が違うときは `content changed` と表示し、`update` で揃えられるようにする        | 作業中の local source で起きる。版だけで「最新」と言わない                                                                 |
| lock の版が source より新しいときは更新せず知らせる                                         | 古い clone を source にして巻き戻す事故を防ぐ                                                                              |
| source の照合に既存の `_entry_matches_source` を使わず、`source-mismatch` も出さない        | あれは local の絶対パスを前提にしていて lock の形では例外になる。概要の決定どおり版と hash で判定する                      |
| ルートの `AGENTS.md` への 1 行は自動で書かず、`after_install` で案内する                    | 導入先の指示ファイルの構成は決まっておらず、自動編集は壊しやすい                                                           |
| `--global`・`--mode link` は受け付けない                                                    | 概要の「対象外」                                                                                                           |

- 衝突が残っている間は、新しい lint と古いガイドが混ざることがある。更新の最後に「衝突を片付けてから lint を実行する」と案内する。
- `install_to = "."` のテンプレートでは、既存の `README.md`・`AGENTS.md` が `seed` として残る。「元のファイルを参照して手で取り込む」と案内する。
- 書き込みは LF。既存ファイルが CRLF なら、`sectioned` は既存の改行に合わせて混在させない。
- `learning-template` の `{topic}` のような名前のフォルダは Windows でも有効。GitHub source でパスの検証に引っかからないかテストに入れる。
- lock が壊れている・新しい schema のときは、テンプレートの操作だけを止め、スキル・フックの操作は動かす。
- lock はコミットされるので、GitHub source の `commit` が進んだだけ（中身が同じ）や、source の種類が違うだけでは書き換えない。
- `execute_file_transaction` は最後に必ず manifest を書く。manifest の無いプロジェクトには空の `.skill-tools/manifest.json` ができ、v1〜v3 は v4 に上がる。導入時に `.skill-tools/` を gitignore するよう案内する。manifest が壊れているとテンプレートの操作も止まる（復旧の前提なので許容する）。

## ルール更新ポイント

- `tools/skill-tools/docs/templates.md` を新規に作り（判定表の正本）、`tools/skill-tools/AGENTS.md` の概念ページの一覧に足す。`safety.md` には「テンプレートの記録は manifest ではなく lock」の 1 項と、衝突時の終了コードを足す。

## 進め方

- **実行主体**: メイン（判定と lock の形が後続の前提になる）。
- **TODO化**: 「lock」「判定（表の全行をテスト先行で）」「install・installed・diff・remove」「update と解決オプション」「status・projects」「docs とコンパニオンスキル」の 6 つ。1 つ目から順に。
- 検証: 一時プロジェクトで次を確かめる。
  - plans を導入し、`plans/` の下にプランのフォルダを複数作り、「導入先固有の運用」に書き足してから更新しても、衝突なしで取り込まれ、どちらも残る。
  - `guides/` の 1 ファイルを手元と上流の両方で変えると、そのファイルだけが衝突として箇所付きで出て、ほかは新版になる。`--theirs` で上流の形になり、`--ours` で手元が残り次の上流の変更でまた知らせる。
  - 途中で中断しても次の操作で戻る。
  - 別の場所へ clone して（`.skill-tools/` なし）`status` が同じ結果になり、local と GitHub のどちらの source でも lock が書き換わらない。CRLF の checkout で `customized` にならない。
  - lock だけのプロジェクトが `status --all-projects` に出て、`prune` で消えない。

## 計画との差分

- `templates` の各コマンドは `_SCOPED_COMMANDS`（`run_scoped`）に載せず、`_PLAIN_COMMANDS` から呼ぶ。`run_scoped` の後処理は manifest と `skill-tools.lock` のためのもので、テンプレートでは台帳への登録だけが要る。
- 境界の見出しが無い `sectioned` は、上流が変わっていなければ衝突にしない（`--ours` のあとも毎回衝突になるため）。上流から消えた `sectioned` は、書き足しを消さないよう、ファイルを残して記録だけ外す。
- `--theirs-all` は衝突だけに効く。衝突していない手元の変更を上流に戻すには `--theirs PATH` を使う。
- `--theirs PATH` を `seed` にも使えるようにした。更新で増えた `seed` は名前しか知らせないので、置く手段が要る。
- 全ファイルが消えているテンプレートは更新せず、`status` は `missing`、`update` は `remove` を案内する。
- source の版が lock より古いときの `status` は、`up-to-date`（または `customized`）のまま、詳細欄に知らせる。
- `status` に `unreadable`（lock が読めない）を足した。`projects list` では `templates` の数だけが `-` になる。
- `templates/changelog.py` を足した（間の版と「導入先の作業」の抜き出し）。
- 検証の結果は [progress/03-install-and-update.md](progress/03-install-and-update.md)。
