---
type: Plan Step
status: implementing-done
---

# Step 2: `skill-tools feedback` の宛先にフックを加える

> [00-overview.md](00-overview.md) の続き。Step1 とは独立。

## やること

`feedback add` / `feedback list` の `--kind` に `hook` を足し、`--kind` を省いたときもフックカタログを探す。保存先は `<fb ルート>/hooks/<フック ID>/`。`feedback resolve` もこの場所を受け付ける。0 件のときの案内に `skill-tools hooks list` を足し、ヘルプ・docs・スキルを合わせる。skill-tools は 0.19.0 にする（着手時に版が進んでいれば、その次のマイナー）。

## 読むべきファイル・実行推奨Grep

**種別を列挙している箇所を漏れなく直すため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/feedback/__init__.py` の `resolve_fb_target()`・`_matches()`・`_missing()`
- 読む: `tools/skill-tools/skill_tools/feedback/records.py` の `KIND_DIRS`・`iter_records()`・`locate()` — 一覧と対応済み化は `KIND_DIRS` から決まる。`locate()` のエラー文言だけは種別を直書きしている
- 読む: `tools/skill-tools/skill_tools/cli/feedback_cmd.py` の `KINDS`・`target_versions()`・`_command_feedback_list()` — `target_versions()` は skill・workflow 以外をツールとみなす。一覧の側は `hook` の版が `None` になるだけで、`current` は空になる
- Grep: `skill, tool|skills, tools|skill\|tool\|workflow|skills\|tools\|workflows|skill / tool|スキル・ツール|all three|3種` を `tools/skill-tools`・`tools/_plugin/my-tools/skills/skill-tools-cli`・`maintenance/docs` に

**フックカタログの読み方を確かめるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/hooks/catalog.py` の `load_hook_catalog()` — `repo-hooks.yaml` が無い source では空、壊れていれば `CatalogError`

**テストの土台を確かめるため（優先度: 中）**

- 読む: `tools/skill-tools/tests/conftest.py` の `write_hook_repo()`・`HOOK_CATALOG`
- 読む: `tools/skill-tools/tests/test_fb.py`・`tests/test_fb_records.py`

## 触るファイル

### 変更（`tools/skill-tools/`）

- `skill_tools/feedback/__init__.py` — フックカタログからの解決、省略時の探索対象、0 件の案内、先頭の docstring
- `skill_tools/feedback/records.py` — `KIND_DIRS` に `hook` → `hooks`、`locate()` の文言
- `skill_tools/cli/feedback_cmd.py` — `KINDS`、版を調べない種別に `hook` を追加、`help`・`description`・例。`resolve` の `--fixed-in` のヘルプとエラー文言も、版かコミットと読めるようにする
- `skill_tools/hooks/catalog.py` — 先頭の docstring の「`hooks` サブコマンドだけが読む」（すでに `status`・`projects report` も読む）
- `tests/test_fb.py`・`tests/test_fb_records.py` — 下の「テスト」
- `README.md` — コマンド表の `feedback` の行
- `docs/cli-reference.md` — `just --justfile maintenance/scripts/justfile skill-tools-help-doc` で作り直す（手編集しない）
- `pyproject.toml`・`CHANGELOG.md` — 0.19.0

### 変更（`tools/_plugin/my-tools/skills/skill-tools-cli/`）

- `SKILL.md` — frontmatter の `description`（フィードバックの対象）、`feedback` 節、前提の版、`meta.version`
- `README.md` — 「使い方フィードバック」節の対象の列挙
- `../CATALOG.md` — `description` の写し。pre-commit が書き直すが自動ではステージされないので、同じコミットに手で入れる

### 変更（アンブレラ）

- `maintenance/docs/tool-companion-skills.md` — ルール更新ポイントのとおり。frontmatter の `description` も対象を列挙している
- `maintenance/docs/index.md` — 上の `description` の写し
- `uv.lock` — skill-tools の版上げで変わったら、ポインタ更新と同じコミットに入れる
- `plans/skill-tools-telemetry/04-telemetry-client.md` — `fb` の `kind`（skill / tool / workflow）に `hook` を足す。先にそのプランが完了・削除されていれば、実装済みの送信側を直す

## 決定事項・注意点／落とし穴

| 決定                                                                                      | 理由                                                                                                                                                       |
| ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 名前はフック ID の完全一致だけ                                                            | カタログの ID は一意で、パスなどの別名が無い                                                                                                               |
| `distributable: false` のフックも宛先にする                                               | このリポジトリの中では使われており、不具合も出る。`hooks list` では `--all` を付けたときだけ見えるので、0 件の案内は `skill-tools hooks list --all` と書く |
| `version`・`installed_version` は `null`。`feedback list` の `current` も空               | カタログにもインストールの記録にもフックの版が無い。ハッシュなどで代用すると、ほかの種別と意味がずれる                                                     |
| フックの FB を `fixed` にするときの `--fixed-in` は、直した agent-compat のコミットを書く | `--fixed-in` は必須だが、フックには版が無い。docs とスキルに書く                                                                                           |
| 既存の FB ファイルは移さない                                                              | フォルダ構成に依存するスクリプトがあり、件数も 1 件だけ                                                                                                    |

- `target_versions()` は skill・workflow 以外をツールとして扱う。`hook` を足し忘れると、同じ名前のツールの版を誤って記録する
- `--kind` を省くとフックカタログも毎回読む。カタログが壊れていても、ほかの種別で 1 件に決まれば保存できること（今の workflow と同じ）。GitHub source では読み込みが少し増える
- 今のフック ID 16 件に、スキル・ツール・workflow と同名のものは無い。省略時の探索を広げても、今の名前が曖昧になることはない
- `rank_skill_risk.py` と `record_dogfood.py` は `fb/skills/` だけを見るので変更しない。既存の 3 種のフォルダ名は変えない
- `SKILL.md` の本文にはスキルフォルダの外のパスを書き足さない（配布先に無い）
- この Mac の `skill-tools-cli` スキルは `--global` で入れたコピーなので、カタログを直しても変わらない。コミット後に `skill-tools skills update --global` を流すかをユーザーに確認する
- 版を上げるコミットには CHANGELOG の見出しを同時に入れる（`tests/test_changelog.py`）

### テスト

- ID だけの指定と `--kind hook` の両方で `fb/hooks/<ID>/` に保存され、パスが表示される。frontmatter は `kind: hook`、版は 2 つとも `null`
- `distributable: false` のフックにも保存できる
- フックと同名のツールがあると、候補を両方出して終了コード 2。保存しない。`--kind hook` なら保存できる
- 0 件の案内に `skill-tools hooks list --all` が含まれる（文字列全体で照合する。今の `test_unknown_name_exits_2` の `assert "skills", "list" in captured.err` は常に真なので、一緒に直す）
- フックカタログが壊れていてもスキル宛てには保存できる。`--kind hook` なら終了コード 2
- `feedback list --kind hook` に出る。`feedback resolve` で対応済みになる

### 検証

1. `tools/skill-tools` のテストが全部通る
2. `SKILL_TOOLS_FB_DIR` を一時フォルダに向けて `skill-tools feedback add notify --text "..."` を実行し、`hooks/notify/` の下のパスが出る（本物の FB に試し書きを残さない）

## ルール更新ポイント

- `maintenance/docs/tool-companion-skills.md`「使い方フィードバック」節: `--kind` の値、解決対象（`repo-hooks.yaml` が指すフックカタログの ID）、保存先のレイアウト、形式の表（`kind`・`target`・`version`）、フックの `--fixed-in` の書き方
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`「feedback」節: 名前にフック ID を使えること、探す種別が 4 つになること、配布されたフックの不具合は skill-tools ではなくフック宛てに残すこと、`--fixed-in` の書き方

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: (1) 実装・テスト・ヘルプ・版・CHANGELOG と、スキルの更新（tools のコミット）、(2) アンブレラの docs・テレメトリのプラン・ポインタ更新、の 2 項目。

## 実行結果

tools の `decd1fd` で実装した（skill-tools 0.19.0）。計画との差分は 1 点だけ: `_plugin/my-tools/skills/CATALOG.md` を同じコミットに入れ忘れ、直後の生成物同期コミット `4601735` に入れた。詳細は [progress/99-completion.md](progress/99-completion.md)。
