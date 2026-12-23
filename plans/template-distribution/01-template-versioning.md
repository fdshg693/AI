---
type: Plan Step
status: implementing-done
---

# Step 1: templates に版と配布の宣言を入れる

## やること

各テンプレートに `template.toml`（版と配布の宣言）と `CHANGELOG.md` を置き、「導入先に届くファイルを変えたら版を上げる」を文書と pre-commit の検査で定める。skill-tools には依存しない。

### `template.toml` の項目

| キー                 | 必須 | 意味                                                                                          |
| -------------------- | ---- | --------------------------------------------------------------------------------------------- |
| `schema`             | ✓    | 形式の版。`1`                                                                                 |
| `version`            | ✓    | semver（`X.Y.Z` のみ）。全テンプレート `1.0.0` から始める                                     |
| `description`        | ✓    | 1〜2 文。`templates list` と検索に出る。使う場面を書く                                        |
| `install_to`         | ✓    | 既定の導入先（ルート相対。ルートなら `.`）                                                    |
| `source`             |      | コピー元を絞るサブフォルダ（`references` など）。省略時はテンプレート全体                     |
| `exclude`            |      | 配らないファイルの glob（`tests/**` など）                                                    |
| `sectioned` / `seed` |      | その種類にするファイルの glob。どちらにも無ければ `managed`                                   |
| `extra`              |      | 別名で置く `seed`（`from` / `to`）。practice-review の `references/profile.md` → `profile.md` |
| `includes`           |      | 一緒に導入するテンプレートと置き場所（`template` / `to`）。threads → plans を `planning` に   |
| `after_install`      |      | 導入後に人が行うことの短い案内（ルートの `AGENTS.md` に足す 1 行、手順の場所）                |

glob は `source` のルートに固定した相対パスに当てる。`*` は 1 階層の中だけ、`**` は 0 階層以上に当たる（`AGENTS.md` はルートの 1 つだけで、`references/AGENTS.md` には当たらない）。`fnmatch`（`*` が `/` をまたぐ）とも gitignore 構文（`/` の無い名前が全階層に当たる）とも違うので、規則と判定例の表を `VERSIONING.md` に置き、小さな正規表現変換で実装する。

テンプレート直下の `README.md`・`CHANGELOG.md`・`template.toml` は常に配らない（宣言不要）。

### テンプレートごとの割り当て

| テンプレート                   | `install_to` | `source`     | `sectioned`             | `seed`                                                                                                                                                       | その他                                                                                                               |
| ------------------------------ | ------------ | ------------ | ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------- |
| applied-quiz・decisions・plans | 同名         | —            | `AGENTS.md`             | —                                                                                                                                                            |                                                                                                                      |
| oss-notes                      | `oss`        | —            | `AGENTS.md`             | —                                                                                                                                                            |                                                                                                                      |
| idea-exploration               | 同名         | —            | `AGENTS.md`（節を追加） | —                                                                                                                                                            | `exclude`: `tests/**`                                                                                                |
| practice-review                | 同名         | —            | `AGENTS.md`             | —                                                                                                                                                            | `extra`: profile、`inbox/.gitkeep`                                                                                   |
| repo-plans                     | 同名         | —            | `AGENTS.md`（節を追加） | `asis.md`・`phase-status.md`                                                                                                                                 |                                                                                                                      |
| threads                        | 同名         | —            | `AGENTS.md`             | —                                                                                                                                                            | `includes`: plans。`exclude`: `link_plans.py`                                                                        |
| knowledge-vault                | `.`          | `references` | —                       | `07-adapting.md` が書き換えを求めるファイルとサンプルデータ（スターターの `adapted`＋`samples` に `vault/_templates/contact.md` を足した範囲）、`.gitignore` | `managed` は `schema.py` 以外の CLI など。「削ってよいもの」や圧縮期間の変更で CLI を直す人には `--local` を案内する |
| spoken-script                  | `.`          | `references` | —                       | `README.md`・`AGENTS.md`・`CLAUDE.md`・`scripts/**`・`templates/**`                                                                                          | `managed` は `tools/script.py`                                                                                       |
| learning-template              | `.`          | `references` | —                       | `**`（すべて）                                                                                                                                               | 導入後は導入先のもの。更新は「元が変わった」の通知だけ                                                               |

## 読むべきファイル・実行推奨Grep

**宣言の中身を決めるため（優先度: 高）**

- 読む: `templates/core/*/README.md` の導入手順、`templates/core/{knowledge-vault/guides/07-adapting,learning-template/guides/04-adapting,spoken-script/guides/adopting}.md` — 何をコピーし、何を書き換えるか
- 読む: `templates/starter/README.md`「構成」、`templates/starter/check_starters.py` — `extended`・`adapted`・`samples` という近い宣言がすでにある

**検査の書き方を合わせるため（優先度: 中）**

- 読む: `templates/core/check_readmes.py` — テンプレートの列挙とエラーの形式（`path:line: message`）
- 読む: `maintenance/scripts/skill/util/skill_version_bump_check.py` — ステージ済みと HEAD の比べ方
- 読む: `maintenance/lefthook/submodule.yml` — 特定のサブモジュールだけに効く glob の先例（`regenerate hook generated files`）
- Grep: `## 導入先固有の運用`（`templates/core/*/AGENTS.md`） — 6 個にあり、すべて最後の節。この前提が崩れていないか

## 触るファイル

### 新規

- `templates/core/VERSIONING.md` — 版の上げ方、CHANGELOG の書式、`template.toml` の項目、ファイルの 3 種（正本）
- `templates/core/<name>/template.toml`・`CHANGELOG.md` — 11 個ずつ
- `templates/core/check_template_versions.py` — 下記の検査
- `templates/core/tests/test_check_template_versions.py` — 正常系と、各検査の失敗

### 変更

- `templates/core/AGENTS.md` — 「配るファイルを変えたら VERSIONING.md に従って版を上げる」を足す
- `templates/core/idea-exploration/AGENTS.md`・`templates/core/repo-plans/AGENTS.md` — 末尾に `## 導入先固有の運用` を足す
- `templates/starter/check_starters.py`・`templates/starter/README.md` — コピー対象の判定を `template.toml`（常に配らないファイル・`exclude`・`source`）から読む
- `templates/.claude/skills/template-create/`（`SKILL.md`・`scaffold_template.py`） — 雛形に `template.toml`・`CHANGELOG.md` を含め、完了条件に検査を足す
- `templates/.claude/skills/template-review/`（`SKILL.md`・`inspect_template.py`） — 基準 7（導入手順）に宣言との一致を足す。`template.toml`・`CHANGELOG.md` を到達不能と数えない
- `maintenance/lefthook/submodule.yml` — `core/**` のときだけ `check_template_versions.py --staged` を走らせるジョブ
- `.github/workflows/umbrella-check.yml` — 形式の検査（差分なし）とテストを走らせる

### `check_template_versions.py` が見ること

- 常に: 全テンプレートに宣言がある、キーと semver が正しい、glob が 1 つ以上のファイルに当たる、`sectioned` のファイルに見出し `## 導入先固有の運用` が 1 つだけあり最後の `##` である、`includes` の参照先がある、CHANGELOG の先頭の版が `version` と同じ
- `--staged`: 配るファイルか `template.toml` の `version` 以外がステージで変わったのに、`version` が HEAD より上がっていなければ失敗。HEAD に `template.toml` が無い（新規）なら見ない
- major を上げたら、CHANGELOG のその版に `### 導入先の作業` がある

## 決定事項・注意点／落とし穴

| 決定                                                                                                                   | 理由                                                                                                   |
| ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------ |
| 版は手で上げる。pre-commit は自動で上げず、失敗させて直し方を示す                                                      | major / minor / patch は導入先への影響の判断で、機械的に決められない。自動の patch では major が隠れる |
| CHANGELOG は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/) の形。major には `### 導入先の作業` を必須にする | skill-tools の CHANGELOG と同じ形。更新時に skill-tools がその節を表示する                             |
| README・CHANGELOG・テストだけの変更では版を上げない                                                                    | 導入先に届かない                                                                                       |
| 複数の端末の作業ブランチで同じ版に上げた場合は、マージ時に版を決め直す                                                 | 両方が CHANGELOG の先頭に足すので必ず衝突し、見落とさない。同じ版で中身が違う状態を作らない            |
| plans を変えても、`includes` している threads の版は上げない                                                           | 導入先では plans を別の導入として記録し、それぞれの版で更新する（Step 3）                              |

- スターターの `STARTER.md` の `extended`・`adapted`・`samples` は残す。スターターは題材に合わせて宣言より広く書き足すことがある（spoken-script の `README.md` など）ので、役割の一致までは求めない。
- `idea-exploration`・`repo-plans` への節の追加は、版を `1.0.0` にする前に済ませる。
- `core/threads/planning/` は Junction で gitignore 済み（CI には無い）。列挙するコードは辿らず、`exclude` にも書かない（当たるファイルが無く検査に落ちる）。
- スクリプト名は `maintenance/scripts/check/check_versions.py`（言語・ツールの版の検査）と区別して `check_template_versions.py` にする。
- `template.toml` の `description` は README の冒頭・選び方ガイドの「使う場面」を縮めたもの。詳しい使い分けの正本は `core/README.md` のまま。

## ルール更新ポイント

- `templates/core/VERSIONING.md` を新規に作り、ルールの正本にする。`core/AGENTS.md`・スキルからはリンクだけを張る。

## 進め方

- **実行主体**: メイン。11 個の宣言は全体の整合が要るので分けない。
- **TODO化**: 「VERSIONING.md と検査（テスト先行）」「11 個の宣言・CHANGELOG と節の追加」「スターターの検査とスキル」「pre-commit・CI」の 4 つ。
- 検証: `check_template_versions.py`・`check_readmes.py`・`check_starters.py` がエラー 0。ガイドを 1 行変えてステージし、版を上げないと失敗し、上げると通ること。

## 計画との差分

- knowledge-vault の `CLAUDE.md`（ルート）も `seed` にした。導入先のルートに置くファイルで、spoken-script と扱いを揃えるため。
- スターターの `STARTER.md` から `source` キーを無くした。コピー元は `template.toml` の `source` で決まる。
- pre-commit のジョブは `glob: core/**` ではなく `only: run` で templates に絞った。`glob` では、配るファイルを消すだけのコミットで検査が飛ばされる。
- major の検査は HEAD との比較ではなく、CHANGELOG の隣り合う版の比較で行う。CI でも検査できる。
- repo-plans・threads の README の「フォルダごとコピーしてから消すもの」に `CHANGELOG.md`・`template.toml` を足した。導入手順の本格的な切り替えは Step 4 のまま。
- 検証の結果は [progress/01-template-versioning.md](progress/01-template-versioning.md)。
