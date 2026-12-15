---
type: Plan Step
status: implementing-done
---

# Step 2: FB に版と対応状況を持たせる

> [00-overview.md](00-overview.md) の続き。`skill-tools-telemetry` の旧 Step2 を引き取り、入っていた版・対応状況を足したもの。

## やること

- `skill-tools --fb` が保存するファイルの先頭に YAML frontmatter を付ける。使い方（引数・標準出力に絶対パスだけを出すこと）は変えない。

  | キー                | 中身                                                                                                                                   |
  | ------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
  | `id`                | UUID                                                                                                                                   |
  | `status`            | `open`（対応後は `resolved`）                                                                                                          |
  | `kind`・`target`    | `skill` / `tool` / `workflow` と、canonical ID・登録キー・workflow id                                                                  |
  | `version`           | FB を書いた時点の source の版。スキルは `meta.version`、ツールは manifest（`pyproject.toml` / `package.json`）の版。workflow は `null` |
  | `installed_version` | 実際に入っていた版。分からなければ `null`                                                                                              |
  | `cli_version`       | skill-tools 自身の版                                                                                                                   |
  | `created`           | UTC の時刻                                                                                                                             |
  | `title`             | 新しい `--fb-title`。省略時は本文の最初の空でない行を 80 文字で切ったもの                                                              |

- `skill-tools fb list [<name>] [--fb-kind K] [--since YYYY-MM-DD] [--all] [--json]` を足す。既定は `open` だけを新しい順に出す。列は `created`・`kind`・`target`・記録した版・**今の source の版**・`status`・`title`・`path`。記録した版と今の版が違えば「その後に変更あり」と分かる。
- `skill-tools fb resolve <path>... --as fixed|wontfix|invalid|duplicate [--fixed-in <版>] [--note "..."]` を足す。frontmatter に `status: resolved`・`resolution`・`fixed_in`・`note`・`resolved_at` を書く。`fixed` では `--fixed-in` を必須にする。
- frontmatter の無い旧形式も読む（種別・対象はパス、時刻はファイル名、題名は本文の先頭行から）。旧形式を `resolve` したら frontmatter を足し、`version` は `null` にする。
- `skill-tools-cli` スキルの `--fb` 節に、書く前に `fb list <name>` で重複を確かめることと、`--fb-title` の付け方を足す。

## 読むべきファイル

**既存の FB を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/feedback/__init__.py`・`cli/fb_cmd.py`・`tests/test_fb.py`
- 読む: `tools/skill-tools/skill_tools/cli/__init__.py` — サブコマンドの登録（`COMMAND_GROUPS`）、`tool_version`、`_redact_fb_text`（実行ログから FB 本文を消す処理）

**版の取り方を確認するため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/catalog/__init__.py` の `_skill_version`、`repo_tools/load.py`、`source/__init__.py`（local・GitHub の両方でファイルを読む方法）
- 読む: `tools/skill-tools/skill_tools/projects/report.py` の `count_current` — ロックも復旧もせずに manifest を読む例
- 読む: `maintenance/scripts/tests/test_registered_cli_versions.py` — 登録済み CLI は `--version` に対応する、という前提

**依存側を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/skill-dogfooding/scripts/record_dogfood.py` の `FB_RE`、`maintenance/scripts/skill/query/rank_skill_risk.py` の `FB_NAME_RE`

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/feedback/records.py` — frontmatter の読み書きと一覧の組み立て
- `tools/skill-tools/skill_tools/feedback/versions.py` — source の版・入っていた版の取得
- `tools/skill-tools/skill_tools/cli/fb_records_cmd.py` — `fb list` / `fb resolve`
- `tools/skill-tools/tests/test_fb_records.py`

### 変更

- `tools/skill-tools/skill_tools/feedback/__init__.py` — frontmatter を付けて保存する
- `tools/skill-tools/skill_tools/cli/fb_cmd.py` — `--fb-title`（`_OPTIONS_WITH_VALUE` にも足す）、`_SUBCOMMANDS` に `fb` と既存の漏れを足す
- `tools/skill-tools/skill_tools/cli/__init__.py` — `fb` の登録、`_redact_fb_text` の対象に `--fb-title`・`--note` を足す。`fb list` の標準出力も `search` と同じく実行ログでは伏せる（題名が本文の先頭なので）
- `tools/skill-tools/tests/test_fb.py` — 「本文をそのまま保存する」前提を改める
- `tools/skill-tools/docs/commands.md`・`README.md`・`CHANGELOG.md`・`pyproject.toml`（マイナーを上げる）
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`・`README.md`
- `maintenance/docs/tool-companion-skills.md`
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`

## 決定事項・注意点／落とし穴

- **入っていた版の決め方**: スキルは CWD のプロジェクトの manifest、無ければグローバルの manifest の `version`。ツールは `<コマンド> --version` を短いタイムアウト（5 秒）で実行する。コマンド名は登録キーと違うことがあるので、manifest の `[project.scripts]` / `bin` から取る。
- link 方式では、プロジェクトの manifest の版は他プロジェクトがストアを更新しても変わらない。`status_cmd.py` と同じく、ストア側の entry の版を優先する。
- 同じスキルが複数の配置先にあって版が違うときは、`1.2.21, 1.2.22` のように重複を除いて全部書く。どのコピーが読まれたかは分からないため。
- 版が取れなくても FB は必ず保存する。manifest の破損・コマンドの失敗・オフラインは `null` にして、終了コードを変えない。
- 管理外のコピーやプラグインとして読み込まれたスキルは `installed_version` が `null` になる。分からないものを source の版で埋めない。
- editable で入れたツールは source と同じ版になる。`uv tool list` の表示は入れた時点の版なので使わない（今は 0.14.1 と出るが、実体は 0.15.0）。
- ファイル名（`<YYYYMMDD-HHMMSS>[-N]-fb.md`）とフォルダ構成は変えない。`record_dogfood.py` と `rank_skill_risk.py` が依存している。
- `rank_skill_risk.py` の「open fb」は「最後の dogfood より新しいファイル」で、ここの `status` とは別物。今回は変えず、docs で区別する。
- `fb_requested` は `--fb` の完全一致か `--fb=` だけを見るので、`fb list --fb-kind` とは干渉しない。ただし `_SUBCOMMANDS` は「サブコマンドより後ろの `--fb` を拾わない」ための一覧なので、`fb` も足す。既に `status`・`sync-skills`・`adopt`・`projects`・`store`・`lock`・`report` が漏れているので、`build_parser()` のサブコマンド一覧と照合するテストを足す。
- frontmatter は `yaml.safe_dump` で書く。壊れた frontmatter は stderr に警告し、旧形式として一覧に出す（一覧は止めない）。本文が `---` で始まる旧形式を frontmatter と誤認しないよう、必須キーの有無で見分ける。
- `resolve` は FB ルートの外のパスとシンボリックリンクを拒否し、一時ファイルからの置き換えで書く。本文は変えない。
- `fb list` は source が読めなくても動かし、「今の版」の列だけ空にする。`<name>` もフォルダ名の一致で探す。
- `user` は入れない。送信を実装する `skill-tools-telemetry` の範囲とする。

## ルール更新ポイント

- `maintenance/docs/tool-companion-skills.md`（このステップ）: 「本文は受け取ったまま（frontmatter は足さない）」を改め、frontmatter・`fb list`・`fb resolve` を書く。対応するコミットの後に `resolve` するところまでを手順にする。「エージェントへの指示」の節（指示の限定・`fb/` の掃除はスキルの仕事ではない）も、`fb list` の確認と `resolve` を含む形に改める
- `maintenance/plugin/skills/skill-dogfooding/SKILL.md`（このステップ）: 問題を直した後に `fb resolve` する
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（このステップ）: 上記。`meta.version` を上げる

## 進め方

- **実行主体**: メイン。
- **TODO化**: (1) 版の取得と frontmatter 付きの保存、(2) `fb list` / `fb resolve`、(3) スキルと規約の更新、の 3 TODO。

## 実行中に判明した変更

- 版は 0.16.0（`tools` の 1 コミットにまとめた）。`fb resolve` の対象パスの拒否と `fb list --since` の書式誤りは終了コード `2`（使用法エラー）にし、`docs/safety.md` の終了コードに足した。
- 旧形式を `resolve` したときは `id` も振る（`version`・`installed_version`・`cli_version` は `null`）。`fb list` は記録した版と今の版が違うとき `current` に ` *` を付ける。題名の既定値は `---` だけの行を飛ばす（本文が `---` で始まる旧形式で題名が `---` になるため）。
