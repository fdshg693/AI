# upstream-docs-sync

## 位置付け

`upstream-docs-sync` は、通常の専門スキルとは異なる保守専用のメタスキルである。回答や成果物を作るためのスキルではなく、上流のドキュメントや CLI ヘルプのスナップショットを持つ知識スキルが、今の上流に追随できているかを点検し、必要なスキルだけを更新する。

追随させる対象は [targets.toml](targets.toml) で宣言する。スキル本文（`SKILL.md`）とスクリプトには対象固有の値を書かない。1 回の起動で 1 対象だけを扱い、引数が無ければ対象の一覧を示して選ばせる。

いわば「スキルをメンテナンスするスキル」であり、保守対象には自分自身を含めない。自分自身の設計変更は、通常の開発作業として人間がレビューする。

## 特別扱いする理由

このスキルは次の理由から、通常のスキルと異なり自動起動させない。

- 外部ドキュメントへのアクセスと CLI の実行を伴う
- 生成済みスナップショットを書き換える
- 差分の解釈結果に基づいて、複数のスキルの説明や手順を書き換える可能性がある
- 誤った一括更新が、以後の作業全体に影響する

そのため `SKILL.md` の `disable-model-invocation: true` を維持し、ユーザーが明示的に呼び出した場合だけ実行する。起動時の動的コンテキストは対象の一覧表示だけにし、取得は対象 ID を付けて Bash で走らせる（対象が増えたとき、起動のたびに全対象を取得すると遅く、CLI 未導入の失敗も並ぶため）。

## 対象

| ID            | 情報源                                               | 生成物                                               | 候補を探す範囲                       |
| ------------- | ---------------------------------------------------- | ---------------------------------------------------- | ------------------------------------ |
| `claude-code` | `claude-code-docs/download_claude_code_reference.py` | `claude-code-docs/output/llms.txt` / `llms-full.txt` | `skills/plugins/cc-knowledge/skills` |
| `claude-cli`  | `claude-cli-docs/generate_claude_help_yaml.py`       | `claude-cli-docs/output/help_result.yaml`            | `skills/plugins/cc-knowledge/skills` |

`skills/plugins/ai-tools-knowledge/skills` の対象（候補を探す範囲もこのフォルダ）。docs と CLI は別 ID にする。1 つの対象の取得が失敗するとその対象の前回値を更新しないので、まとめると CLI 未導入の端末で docs 側の基準まで止まるため。

| ID                    | 取得元のスキル        | 生成物                                                               | 前提                  |
| --------------------- | --------------------- | -------------------------------------------------------------------- | --------------------- |
| `antigravity-docs`    | `antigravity-docs`    | `output/llms.txt`（gitignore 済み）                                  | ネットワーク          |
| `agy-cli`             | `agy-cli-docs`        | `output/help_result.yaml`                                            | `agy` CLI             |
| `cline-docs`          | `cline-docs`          | `output/llms.txt` / `llms-full.txt`                                  | ネットワーク          |
| `cline-cli`           | `cline-cli-docs`      | `output/help_result.yaml`                                            | `cline` CLI           |
| `codex-docs`          | `codex-docs`          | `output/llms.txt` / `llms-full.txt`（gitignore 済み）                | ネットワーク          |
| `codex-cli`           | `codex-cli-docs`      | `output/help_result.yaml`                                            | `codex` CLI           |
| `copilot-cli`         | `copilot-cli-docs`    | `output/help_result.yaml` と `output/topics/*.txt`・`commands/*.txt` | `copilot` CLI         |
| `cursor-docs`         | `cursor-docs`         | `output/llms.txt`                                                    | ネットワーク          |
| `cursor-cli`          | `cursor-cli-docs`     | `output/help_result.yaml`                                            | Cursor の `agent` CLI |
| `github-copilot-docs` | `github-copilot-docs` | `output/llms.txt`                                                    | ネットワーク          |
| `kilo-docs`           | `kilo-code-docs`      | `output/llms.txt`                                                    | ネットワーク          |
| `kilo-cli`            | `kilo-cli-guide`      | `output/help_result.yaml`                                            | `kilo` CLI            |

`chat-skills/_plugin/chat-apps-knowledge/skills` の対象（候補を探す範囲もこのフォルダ）。

| ID             | 取得元のスキル | 生成物                                                                   | 前提                    |
| -------------- | -------------- | ------------------------------------------------------------------------ | ----------------------- |
| `ai-chat-apps` | `ai-chat-apps` | `output/claude-index.md` / `chatgpt-index.md`（`download_index.py all`） | ネットワーク（約 1 分） |

- `agy-cli-docs` のコミット済み出力は Windows で作られている（`agy.exe`）。Mac で取り直すとコマンド名の表記だけの差分が出る。スクリプトでは吸収せず、報告で環境差と分かるようにする。

### 乗せていないもの

- `vscode-copilot-docs`: excerpt は上流の取得ではなく、LLM（`aim` CLI）が `others/vscode-docs` の出力から選んだ抜粋で、人がレビューしてから置く。上流の差分で機械的に追随させるものではない。
- `ai-chat-apps` の `download_url_index.py`（`download_index.py` の部品）と `fetch_claude_pages.py`（記事の都度取得）。
- topics・cicd・others などのプラグインの取得スクリプト。必要になったら同じ形で `targets.toml` に足す。

生成物の `fetched_at` は取得時刻であり、更新要否の根拠にしない。内容差分の取得は [scripts/refresh_and_diff.py](scripts/refresh_and_diff.py) が Python の unified diff として行い、出力ごとに `temp/upstream-docs-sync/diff/<ID>/` の下の個別ファイルへ書き出す。差分の分け方は次の「差分の書き出し」。

## 差分の書き出し

`temp/upstream-docs-sync/diff/<ID>/` に置くもの（実行のたびにその対象の分を消して作り直す）:

| ファイル             | 中身                                                                                                        |
| -------------------- | ----------------------------------------------------------------------------------------------------------- |
| `<名前>.diff`        | 出力 1 つ分の差分                                                                                           |
| `<名前>.partNN.diff` | 200KB を超える差分の分割片。hunk の境目で切り、それでも超える hunk は行の境目で切って `@@` ヘッダを付け直す |
| `_bundle-NN.txt`     | 要約サブエージェント 1 つが読む差分ファイルの一覧（1 行 1 絶対パス、合計 200KB まで）                       |
| `_index.tsv`         | 全差分ファイルの束の番号・バイト数・行数・元の出力。束に入れなかったものは束の番号が `-`                    |

- 小さい差分は束にまとめる。glob の出力（`copilot-cli` の topics/commands など）は 1 回で数十ファイルの差分が出るので、差分ファイルごとにサブエージェントを起動すると数十体になるため。
- 差分の合計が 3MB を超える出力（`Oversize`）は束に入れず、起動元がユーザーに確認する。`claude-code` の `llms-full.txt`（約 10MB）はページの並びが変わるだけで差分が 15MB を超え、分割しても 80 片を超える。この場合は `llms.txt`（ページ一覧）の差分だけで十分なことが多い。
- 区切りの大きさ（200KB）は、Haiku のコンテキストに余裕を持って収まる量。定数はスクリプト先頭の `PIECE_BYTES`・`OVERSIZE_BYTES`。
- 標準出力には件数・合計・大きい数件（`Oversize` の片は除く。除かないと `claude-code` では llms-full.txt の片で埋まり、束に入る llms.txt の差分が見えない）・束ファイル・`Oversize` だけを出し、全件は `_index.tsv` に回す。起動元は束ファイルのパスをサブエージェントに渡すだけで、中身を読まない。
- 生成スクリプト自身の出力は、成功したときは出さず、失敗したときだけ末尾 20 行を出す（手順 3 の切り分けに要るのは失敗時の末尾だけ）。

## サブエージェントのモデル

| 手順                | モデル   | 理由                                                                                                                  |
| ------------------- | -------- | --------------------------------------------------------------------------------------------------------------------- |
| 4. 差分の要約       | `haiku`  | 差分から変更点を拾うだけで判断が軽く、束の数だけ起動するので単価が効く                                                |
| 5. 影響スキルの特定 | `haiku`  | カタログと候補スキルの読み比べ。「要確認」と根拠が薄い候補だけ `sonnet` で読み直す                                    |
| 6. スキルの編集     | `sonnet` | 推測で仕様を足さない・既存の記述やユーザーの変更を保つ判断が要る。値の置き換え 1〜2 か所で済むものだけ `haiku` でよい |

- `model` を省くと起動元のモデルを継ぐ。起動元は Opus で動いていることが多く、要約を数体並べると高くつくので、SKILL.md で必ず指定させる。
- 2026-12-06 のドッグフード（`codex-cli` の既存差分での手順 4〜7、`copilot-cli`・`claude-code` の scratch 差分での手順 4）で見直し、割り当ては変えなかった。
  - 手順 4: Haiku の要約で意味のある取りこぼしは確かめた約 40 件中 2 件（約 5%）。どちらも同じフラグの説明文の意味の変化だったので、モデルは上げず、指示に「説明文の意味の変化も挙げる・表記だけの変更は挙げない」を足した。
  - 手順 5: Haiku は「〜なら更新」という条件付きの候補を更新対象として返す（3 件中 2 件が読み直しで対象外になった）。モデルは上げず、出力に「要確認」の区分を足して `sonnet` の読み直しに回す形にした。
- 2026-12-06〜07 の本番（`claude-cli`・`claude-code`）でも割り当ては変えなかった。
  - 手順 4・5 の Haiku は 1 対象あたり要約 30〜120 秒・特定 140〜220 秒。「要確認」は Sonnet の読み直し（15〜40 秒）で全件決着した。
  - 手順 5 の Haiku は「差分が原因で古くなった」と「前から誤っていた」を区別しない。Sonnet が旧版と比べて初めて分かったので、出力に「既存の誤り」の区分を足し、ユーザーに直すかを確かめる形にした。
  - 手順 6 の Haiku は値の置き換えなら十分だが、周りの括弧の全角・半角に合わせなかった。指示に「周りの表記に合わせる」を足した。

### `aim` を使わない理由

手順 4（差分の要約）は LLM CLI の `aim` でも代わりにできるが、使わない（2026-12-06 決定）。手順 5・6 はファイルの探索・編集を伴うのでエージェントが要り、置き換えられるのは手順 4 だけ。そのために CLI の導入と API キーを前提にし、未導入の端末での切り戻しを書くとスキルが複雑になる。Haiku のサブエージェントで十分安くできる。

## 対象の足し方

`targets.toml` に `[[targets]]` を 1 ブロック足す。パスはすべてリポジトリのルートからの相対パス。

```toml
[[targets]]
id = "example"                         # 起動時の引数。state/<id>/ と diff/<id>/ の名前にもなる
label = "Example のドキュメント"         # 表示用。変えても前回値は失われない
skills_dir = "skills/plugins/<plugin>/skills"   # 候補スキルを探すフォルダ
catalog = "skills/plugins/<plugin>/skills/CATALOG.md"  # 一次スクリーニングに使うスキル一覧
hint = "候補を拾うときの優先方針（どのスキルを優先的に候補に入れるか）"

[[targets.generators]]                 # 取得スクリプト。書いた順に 1 回ずつ走らせる
script = "skills/plugins/<plugin>/skills/<skill>/download_xxx.py"
args = ["--force"]

[[targets.outputs]]                    # 差分を取るファイル。1 スクリプトが複数書くなら複数並べる
path = "skills/plugins/<plugin>/skills/<skill>/output/xxx.txt"
volatile = ['^\s*fetched_at:.*$']      # 省略時はこの値。内容と関係なく毎回変わる行の正規表現

[[targets.outputs]]                    # 書くファイルの組が毎回変わるなら path の代わりに glob
glob = "skills/plugins/<plugin>/skills/<skill>/output/commands/*.txt"
```

- `glob`: 取得の前後で一致したファイルの和集合を比べる。増えたファイルは全文追加、消えたファイルは全文削除の差分になる。一致したファイルは `state/<id>/manifest.txt` に記録し、次回はそこから消えたファイルも拾う。
- `volatile`: 書くと既定を置き換えるので、`fetched_at:` も落としたいなら一緒に並べる。CLI ヘルプの `version:` 行（CLI を上げただけで変わる）、取得スクリプトが書く `generated_at:` などを足す。記事ごとの更新日など、内容の更新そのものを表す行は入れない。

足したら次を確かめる。

- `python scripts/refresh_and_diff.py --list` に出る。
- 対象のスキルを `SKILL.md` の `meta.requires_skills` に足し、`meta.version` を上げる（危うさランキングとスキル・ツールの関係グラフは `requires_skills` しか見ないため）。
- 上の「対象」の表を更新する。

初回の実行は前回値が無いので、取得前の出力（コミット済みのスナップショット）を基準にする。そのため出力をコミットしている対象では、最後にコミットしてから今までの上流の変化が初回から差分に出る（2026-12-07 の初回では docs 系 5 対象で 40KB〜660KB）。差分を出さずに基準だけを作りたいなら、初回の差分を処理しないと決めてから回す。出力も無い（gitignore された出力を新しい端末で初めて取る、など）ときは、差分を出さずに取得結果を前回値として記録し、`Baseline created` と出す。

## 前回値（`state/`）

`state/<ID>/` は前回この対象を処理した時点の出力の内容で、差分の「変更前」に使う。ファイル名は出力のパスから決める（label から決めると、label を変えたときに前回値が見つからず、差分が黙って消えるため）。

- gitignore 済みで、端末ごとに持つ。llms-full.txt のスナップショットは約 10MB あり、同じ内容を skills 側の出力でも追跡しているため、git では追跡しない。端末ごとに基準はずれるが、初回は pull 済みの出力を基準にするので実害は小さい。
- 取得を伴う実行の最後に今の出力の内容で書き換える。生成スクリプトが失敗したときは書き換えない（再実行で同じ差分を取れるように）。
- `--no-fetch` は取得せず、前回値と今の出力を比べるだけで、前回値を書き換えない。前回値の移し替えや命名を確かめるときに使う。

## 対象ごとの傾向（2026-12 のドッグフード）

| 対象                                             | 取得時間 | 傾向                                                                                                                             |
| ------------------------------------------------ | -------- | -------------------------------------------------------------------------------------------------------------------------------- |
| `claude-cli`・`codex-cli`・`copilot-cli`         | 1〜5 秒  | 差分は小さく、束 1 つで済む。差分が無くても `fetched_at:` だけ書き換わるので戻す                                                 |
| `claude-code`                                    | 約 5 秒  | 1 か月分で `llms-full.txt` が `Oversize`（7MB）になった。`llms.txt` の差分だけで影響を特定でき、本文は新しい出力を `rg` して確認 |
| `cline-docs`・`kilo-docs`                        | 1 秒前後 | 1 か月で差分が約 650KB・束 4 つになる。こまめに回すほうが安い                                                                    |
| `cursor-docs`・`github-copilot-docs`             | 1 秒前後 | 1 か月の差分が 40〜80KB で束 1 つ                                                                                                |
| `antigravity-docs`・`codex-docs`                 | 1〜2 秒  | 出力が gitignore 済みなので、端末の初回は差分なしで基準だけを作る                                                                |
| `ai-chat-apps`                                   | 約 70 秒 | 取得だけが遅い（記事索引を 2 サイト分たどる）                                                                                    |
| `agy-cli`・`cline-cli`・`cursor-cli`・`kilo-cli` | —        | CLI が入っていない端末では `FAILED`（前回値は作られず、壊れない）。CLI のある端末で回す                                          |

## 保守時の原則

- 取得スクリプトを正規の情報源として実行し、生成物を手編集しない。
- 差分ファイルはエージェント自身が全文を読むのではなく、サブエージェントに要約させてから使う。差分は巨大になりやすく、直接コンテキストに載せると以降の作業を圧迫するため。
- 起動元に返すスクリプトの出力は判断に要る要点（件数・場所・失敗）だけにし、全件は索引ファイルに書く。出力を足すときも、件数に比例して伸びる行を標準出力に出さない。
- サブエージェントには `model` を必ず指定する（上の「サブエージェントのモデル」）。
- サブエージェントの要約に現れたフラグ、サブコマンド、機能名、URL/slug から影響範囲を絞り、無関係なスキルを変更しない。
- 公式情報にない仕様を推測して補わない。
- 候補は `catalog` だけでなく `skills_dir` の本文の語句検索（`rg -l`）でも拾う。本文でしか触れない語（`untrusted` など）は `catalog` に現れない。
- CLI・SDK・設定スキーマは別の面として扱う。CLI のヘルプから消えた値が SDK の型には残っていることがある（2026-12 の `codex` の `untrusted`）。CLI の差分を他の面へ広げる前に、その面の一次情報（`--help`・設定スキーマ・型定義）で確かめる。
- 取得に失敗した情報源を最新とみなさない。
- `CATALOG.md` は生成物なので直接編集せず、frontmatter を変更した場合だけ `maintenance/scripts/plugin_meta/generate/generate_skills_catalog_md.py` で再生成する。
- `temp/upstream-docs-sync/` は差分レポート用の作業領域であり、コミットしない。

## 前提

- スクリプトは `targets.toml` を `tomllib` で読むので Python 3.11 以上が要る（`python` で起動される）。
- 取得スクリプトは `uv run --project <リポジトリのルート>` で走らせる。対象ごとに要る CLI（`claude` など）やネットワークは、その取得スクリプトの前提に従う。

## ファイル構成

```text
upstream-docs-sync/
├── SKILL.md                         # Claude Code が実行時に読む手順
├── README.md                        # 人間向けの設計意図・保守規約
├── targets.toml                     # 対象の宣言
├── scripts/
│   └── refresh_and_diff.py          # 対象 1 件の取得と差分生成
└── state/                           # 前回値（gitignore 済み）
```
