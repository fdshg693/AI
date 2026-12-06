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

生成物の `fetched_at` は取得時刻であり、更新要否の根拠にしない。内容差分の取得は [scripts/refresh_and_diff.py](scripts/refresh_and_diff.py) が Python の unified diff として行い、出力ごとに `temp/upstream-docs-sync/diff/<ID>/` の下の個別ファイルへ書き出す。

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
```

足したら次を確かめる。

- `python scripts/refresh_and_diff.py --list` に出る。
- 対象のスキルを `SKILL.md` の `meta.requires_skills` に足し、`meta.version` を上げる（危うさランキングとスキル・ツールの関係グラフは `requires_skills` しか見ないため）。
- 上の「対象」の表を更新する。

初回の実行は前回値が無いので今の出力を基準にし、過去の差分を変更として拾わない。

## 前回値（`state/`）

`state/<ID>/` は前回この対象を処理した時点の出力の内容で、差分の「変更前」に使う。ファイル名は出力のパスから決める（label から決めると、label を変えたときに前回値が見つからず、差分が黙って消えるため）。

- gitignore 済みで、端末ごとに持つ。llms-full.txt のスナップショットは約 10MB あり、同じ内容を skills 側の出力でも追跡しているため、git では追跡しない。端末ごとに基準はずれるが、初回は pull 済みの出力を基準にするので実害は小さい。
- 取得を伴う実行の最後に今の出力の内容で書き換える。生成スクリプトが失敗したときは書き換えない（再実行で同じ差分を取れるように）。
- `--no-fetch` は取得せず、前回値と今の出力を比べるだけで、前回値を書き換えない。前回値の移し替えや命名を確かめるときに使う。

## 保守時の原則

- 取得スクリプトを正規の情報源として実行し、生成物を手編集しない。
- 差分ファイルはエージェント自身が全文を読むのではなく、サブエージェントに要約させてから使う。差分は巨大になりやすく、直接コンテキストに載せると以降の作業を圧迫するため。
- サブエージェントの要約に現れたフラグ、サブコマンド、機能名、URL/slug から影響範囲を絞り、無関係なスキルを変更しない。
- 公式情報にない仕様を推測して補わない。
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
