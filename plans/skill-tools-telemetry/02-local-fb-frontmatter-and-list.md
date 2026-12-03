---
type: Plan Step
status: planning-breakdown
---

# Step 2: ローカル FB に frontmatter を付け、`fb list` を追加

> [00-overview.md](00-overview.md) の続き。AWS とは独立に進められる。

## やること

- `skill-tools --fb` が保存する FB ファイルの先頭に YAML frontmatter を付ける（種別・対象 ID・対象のバージョン・skill-tools のバージョン・ユーザー名・作成時刻 UTC・タイトル・`id`（UUID）・`status: open`）。タイトルは新しい `--fb-title`、省略時は本文の最初の空でない行を 80 文字程度で切ったもの。
- 新しいサブコマンド `skill-tools fb list [<name>] [--fb-kind ...] [--since YYYY-MM-DD] [--json]` を追加する。各ファイルの **frontmatter だけ**を読み、`created<TAB>kind<TAB>target<TAB>version<TAB>title<TAB>path` を新しい順に出す。
- frontmatter だけ読む仕組み: ファイルを行単位で読み、先頭行が `---` でなければ frontmatter 無しとして最初の非空行だけ読んで打ち切る。`---` で始まれば閉じの `---` まで読んで止める（上限 4KB 程度で打ち切り）。本文全体は読まない。
- frontmatter の無い旧形式のファイルも一覧に出す（種別・対象はパスから、時刻はファイル名から、タイトルは最初の非空行）。

## 読むべきファイル

**既存の FB 実装を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/feedback/__init__.py` — 保存先の解決・排他作成・ファイル名規則
- 読む: `tools/skill-tools/skill_tools/cli/fb_cmd.py` — `--fb` が独立パーサで動く仕組み（`fb_requested` と `_SUBCOMMANDS`）
- 読む: `tools/skill-tools/tests/test_fb.py` — 既存テストの書き方と、本文を「そのまま書く」前提のアサーション

**サブコマンド追加の作法を確認するため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/cli/__init__.py` — サブコマンドの登録と `--help` のまとまり
- 読む: `tools/skill-tools/skill_tools/cli/projects_cmd.py`— `--json` と TSV 出力の慣習
- Grep: `_skill_version` — カタログから `meta.version` を取る既存関数（frontmatter の `version` に使う）

**依存側を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/record_dogfood.py` の `FB_RE` と `maintenance/skill-risk/dogfood.yaml` — ファイル名形式への依存
- 読む: `maintenance/scripts/skill/query/rank_skill_risk.py` の `FB_NAME_RE` — 同上

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/feedback/listing.py` — frontmatter だけを読むパーサと一覧の組み立て
- `tools/skill-tools/skill_tools/cli/fb_list_cmd.py` — `fb list` サブコマンド（`fb_cmd.py` に統合してもよい）
- `tools/skill-tools/tests/test_fb_list.py`

### 変更

- `tools/skill-tools/skill_tools/feedback/__init__.py` — 保存時に frontmatter を付ける。`FbTarget` にバージョンを持たせる
- `tools/skill-tools/skill_tools/cli/fb_cmd.py` — `--fb-title` の追加（`_OPTIONS_WITH_VALUE` にも）、`_SUBCOMMANDS` に `fb` を追加。既存の漏れ（`projects`・`store`・`status`・`lock`・`report`・`sync-skills`・`adopt`）も埋め、`add_parser` の一覧と照合するテストを足す
- `maintenance/docs/tool-companion-skills.md` — 「frontmatter は足さない」の記述を改める
- `tools/skill-tools/skill_tools/cli/__init__.py` — `fb` サブコマンドの登録
- `tools/skill-tools/tests/test_fb.py` — frontmatter 付きの保存内容に合わせる
- `tools/skill-tools/docs/commands.md` — 「frontmatter は足しません」の記述を改め、`fb list` の節を追加

## 決定事項・注意点／落とし穴

- ファイル名・ディレクトリ構成は変えない（`record_dogfood.py` の `FB_RE`、`rank_skill_risk.py` の `FB_NAME_RE` が依存）。
- frontmatter の `status: open` は FB 自体の処理状態。`rank_skill_risk.py` の「open fb」（最後の dogfood より新しいファイル）とは別物なので、docs で混同しない書き方にする。
- frontmatter は `yaml.safe_dump` で書き、タイトル・ユーザー名にコロンや改行が入っても壊れないようにする。読む側も `safe_load` で、壊れた frontmatter は警告を stderr に出して旧形式扱いにする（一覧は止めない）。
- `--fb` は `fb_requested` が「サブコマンド名より前の `--fb`」で判定する。サブコマンド名 `fb` を `_SUBCOMMANDS` に入れ忘れると `skill-tools fb list --fb-kind skill` が誤って `--fb` モードに入る。`--fb-kind` は `--fb` と前方一致しないが、`--fb=` 判定との干渉もテストで押さえる。
- `fb list <name>` の名前解決は `--fb` と同じ `resolve_fb_target` を使うが、カタログが読めないとき（オフライン等）はディレクトリ名一致にフォールバックする。一覧は読むだけなので source 不要で動くことを優先する。
- `version` は FB 作成時点の**カタログ**の `meta.version`（ツール・workflow は無し → `null`）。インストール済みの版とずれうるが、どの本文を見て書いたかの近似としてはカタログが妥当。
- `id`（UUID）は Step4 の送信レコードの ID と同じ値にし、ローカルとサーバーの FB を突き合わせられるようにする。

## ルール更新ポイント

- `tools/skill-tools/docs/commands.md`（このステップ）: `--fb` の保存形式と `fb list`
- `maintenance/docs/tool-companion-skills.md`（このステップ）: 「frontmatter は足さない」を改める
- `maintenance/docs/tool-companion-skills.md` は Step5 でまとめて更新する

## 進め方

- **実行主体**: メインがそのまま実装する。
- **TODO化**: (1) frontmatter 付き保存 + テスト、(2) `fb list` + テスト + docs の 2 TODO（各 1 コミット）。
