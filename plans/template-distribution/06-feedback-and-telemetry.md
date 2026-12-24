---
type: Plan Step
---

# Step 6: フィードバックと利用記録にテンプレートを含める

## やること

`feedback` とイベントの記録・送信・集計に種別 `template` を足す。[Step 5](05-ingest-api.md) のデプロイの確認が済んでから公開する。

- `feedback add <テンプレート名>`（`--kind template`）: 書いた時点の source の版と、このプロジェクトに入っている版を記録して保存し、送る。`feedback list` は今の版と並べ、`feedback resolve --fixed-in` には版を書ける
- イベント: `templates install` / `update` / `remove` が成功したら `events.jsonl` に記録し、送る
- `projects report --kind template`: 今の導入数と累計回数

editable install の端末では、push の前でもこの版が動く。デプロイの確認が済むまで、`templates install` / `update` / `remove` と、テンプレート宛ての `feedback add` には `SKILL_TOOLS_TELEMETRY_DISABLE=1` を付ける（付けないと `rejected` になり、記録が失われる）。

## 読むべきファイル・実行推奨Grep

**種別を足す箇所を漏らさないため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/feedback/records.py`・`feedback/__init__.py`・`feedback/versions.py`・`cli/feedback_cmd.py` — `KIND_DIRS`、宛先の探索、版の取得
- 読む: `tools/skill-tools/skill_tools/projects/events.py` — `KINDS` と `validate`（`version` は今はスキルだけ）
- 読む: `tools/skill-tools/skill_tools/cli/recording.py`・`projects/report.py`・`cli/report_cmd.py`
- Grep: `"hook"`（`tools/skill-tools/skill_tools/`） — 種別が 2〜4 個の前提で書かれた分岐

**送る内容を確かめるため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/telemetry/records.py`・`docs/telemetry.md`

## 触るファイル

### 変更

- `tools/skill-tools/skill_tools/feedback/{__init__,records,versions}.py`・`cli/feedback_cmd.py` — `template` の宛先・版・説明文
- `tools/skill-tools/skill_tools/projects/events.py` — 種別の追加と、`template` に `version` を許す
- `tools/skill-tools/skill_tools/cli/recording.py`・`cli/templates_cmd.py` — 成功後の記録
- `tools/skill-tools/skill_tools/projects/report.py`・`cli/report_cmd.py` — lock からの導入数
- `tools/skill-tools/tests/` — `test_fb.py`・`test_fb_records.py`・`test_projects_events.py`・`test_projects_recording.py`・`test_report.py`・`test_telemetry.py`
- `tools/skill-tools/docs/{telemetry,projects}.md`・`docs/cli-reference.md`（生成物）・`README.md`・`CHANGELOG.md`・`pyproject.toml`（マイナー）
- `tools/_plugin/my-tools/skills/skill-tools-cli/` — フィードバックの説明

## 決定事項・注意点／落とし穴

| 決定                                                                                                            | 理由                                                                             |
| --------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| イベントは 1 テンプレート 1 件。`includes` の子も別に 1 件                                                      | 版を別々に持つため                                                               |
| 衝突が残った更新も `update` として 1 件記録し、解決だけの再実行では記録しない。ファイル名や衝突の有無は送らない | 版が進んだのは 1 回。送る項目を増やさない                                        |
| `feedback add` を `--kind` なしで使うと、テンプレートも探す                                                     | 今の動作に合わせる。同じ名前のスキルなどがあれば、今までどおり候補を出して止まる |
| `docs/telemetry.md` の「送るもの」を同じコミットで更新し、CHANGELOG にも書く                                    | 既定で送る記録なので、対象が増えたことを利用者に知らせる                         |

- 導入数は `events.jsonl` からではなく lock から数える（スキルが manifest から数えるのと同じ）。手動コピーの検出（`unmanaged`）は対象にしない。
- 古い skill-tools が `template` の行を含む `events.jsonl` を読むと、集計ではその行を数えずに飛ばす。`read_events`（厳格な読み取り）を使う箇所が無いかを確かめる。
- テンプレートが同じプロジェクトに 2 か所入っているとき、FB の `installed_version` は値が違えば並べて書く（ツール・スキルの既存の `join_versions` に合わせる）。

## 実行中に判明した変更

- 同じテンプレートがプロジェクトの 2 か所にあるときもイベントは 1 件にした（スキルの複数 target と同じ）。2 か所目への導入と、ほかの場所に残っているうちの削除は記録しない。
- `update` は版が変わったときだけ記録する。版が同じまま中身だけ変わった取り込みは記録しない。
- `templates/install.py` も変更した。操作の種類は出力の行からでなく、planner が `TemplateOperation` として返す。
- 送る形は、`infra` の `handler.py` の `build_item` に手元で通して確かめた（`event` の 3 操作と `fb`）。
- `read_events`（厳格な読み取り）を使うコマンドは無かった。集計は `read_events_lenient` だけ。
- Windows では `test_concurrent_appends_keep_every_line` と `test_tool_entry_uses_the_readme_for_lexical_text_only` が、この変更の前から失敗する。

## ルール更新ポイント

- 既存の `tools/skill-tools/AGENTS.md`・`docs/telemetry.md` の範囲で足りる。新しいルールファイルは作らない。

## 作業単位

- [x] 実装・テスト・docs・スキル — skill-tools 0.26.0。`tools` の `windows` ブランチの `89f1b07`
- [ ] 公開 — [Step 5](05-ingest-api.md) の「mac の結果の確認」が済んでから `tools` → アンブレラの順に push する
- [ ] 公開後の確認 — 実際の収集 API へ `event` と `fb` を 1 件ずつ送り、`telemetry/sent.jsonl` で `sent` になる

## 中断メモ

- **済んだこと**: 送る側の実装・テスト・文書（`tools` の `89f1b07`）。ローカルのコミットだけで、**未 push**
- **残り**: 公開と、公開後の確認
- **次にやること**: `tools` → アンブレラの順に push する（ユーザーの指示を得てから）
- **再開条件**: Step 5 のデプロイの確認が済むこと

## 進め方

- **実行主体**: メイン（Windows）。
- 検証: テストの送信先に対し、`template` の `event` と `fb` が API の契約どおりの形で送られる。公開後に、実際の収集 API へ 1 件ずつ送り、`telemetry/sent.jsonl` で `sent`（`rejected` でない）になる。送信を止める設定が `template` にも効く。
