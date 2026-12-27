---
type: Design Decision
title: ツールへの使い方スキル併設
description: Explains the repository's pattern of pairing a CLI (under tools/, agent-compat/, or a registered one under workflow/) with a SKILL.md that documents just its non-obvious usage decisions (e.g. tools/_plugin/my-tools/skills/aim-cli for the `aim` CLI), so a human or agent isn't left guessing which flag/model/enum value to pick, and how usage feedback is stored with `skill-tools feedback add` (one file per note under a configured fb root, gitignored) instead of a per-tool feedback flag. Use when adding a new tool and deciding whether it needs a companion skill, when writing one, or when recording usage feedback about a skill, tool, workflow, or hook.
tags: [tools, repo-wide]
generated: { by: reference_agent/cursor-grok-4.7, at: 2026-10-13T04:10:00Z }
status: stable
---

# ツールへの使い方スキル併設

`tools/`配下のCLI・スクリプトと、`agent-compat/`・`workflow/`の登録済みCLIは、必要に応じて対応する使い方スキル（例: `tools/llm/aim`に対する`tools/_plugin/my-tools/skills/aim-cli`）を持つ。人間・エージェントが実行方法に迷わないための補助であり、すべてのツールに機械的に用意するものではない。

## 併設するかどうかの判断

`--help`だけで完結するツールには不要。次のように**判断が絡む**部分がある場合にだけ検討する。

- どのenum値・フラグを選ぶべきかの判断基準（例: `aim` のモデル略記。正本はその PC の `models.json` の `default` と `aim --list-models`。特定略記をリポジトリの基本線にしない）
- 出力フォーマットや終了コードの意味論で、扱いを誤ると後続処理に影響するもの
- ログファイルの意味論（例: `tools/llm/aim/logs/<trace.tool>/<日付>/<session-id>.jsonl`はプロンプトと応答本文も保存し、`cost`は常に空、という仕様を知らないと機微情報の扱いや費用の集計を誤る）

## 置き場所

使い方スキルは`maintenance/plugin/skills/`ではなく、Claude Codeプラグイン配下（`tools/`のCLIなら`tools/_plugin/my-tools/skills/<tool-name>/`、`agent-compat/`のCLI（`agent-logs`・`agent-live`など）なら`agent-compat/_plugin/agent-compat-tools/skills/<tool-name>/`、`workflow/`の登録済みCLI（`agentflow-workflows`など）なら`workflow/_plugin/workflow-tools/skills/<tool-name>/`）に置き、`ai-tools.yaml`へ通常のスキルとして登録する（[ai-tools-config](./ai-tools-config.md)参照）。対象ツール自体がこのリポジトリ外でも使えるものである以上、スキルもマーケットプレイス・skills-siteの配布対象にする。`maintenance/plugin/`直下には置かない。

## 責務の境界: セットアップは扱わない

使い方スキルは**使い方のみ**を扱い、インストール・初期セットアップには踏み込まない。

- 前提条件（PATH上に`aim`が必要、`OPENROUTER_API_KEY`が必要、等）はfrontmatterの`#`コメントと本文冒頭の「前提条件」節に明記する
- 前提条件が満たされていない場合、スキル自身がインストールを試みるのではなく、ツールのREADME.mdのセットアップ手順をユーザーに案内するよう指示する

## frontmatterのmeta

対象ツールへの依存を`meta:`に反映する。

```yaml
meta:
  requires_repo_tools: aim
  requires_install: cd tools/llm/aim && pnpm add -g .
  requires_env: OPENROUTER_API_KEY
```

詳細は[skill-meta-fields](./skill-meta-fields.md)参照。

## 使い方フィードバック（`skill-tools feedback`）

使い方・スキル本文・挙動についてのフィードバック（FB）は、各ツールの独自フラグでは残さない。`skill-tools feedback add`に一本化する。各ツールはFBの入口を実装しない。`skill-tools-cli`以外のスキルもFBの入口に言及しない。FBを残す判断は`skill-tools-cli`だけが持つ。

### 取得

`feedback add`はファイルに保存する。グローバル設定で送信に同意した端末では、同じ内容（本文を含む）に送信者の名前（設定の`telemetry.user`、無ければグローバルのGitの`user.name`）を付けて収集APIへも送る（既定では送らない。スキルの実行や埋め込みなど、ほかのAPIは呼ばない）。送信に失敗しても保存の結果は変わらない。送る内容と止め方は`tools/skill-tools/docs/telemetry.md`。各フラグの正本は`skill-tools feedback add --help`。

```bash
skill-tools feedback add <name> [--kind skill|tool|hook|template] [--title "<1行>"] [--text "<本文>"]
echo "<本文>" | skill-tools feedback add <name>
```

- `<name>`はスキル名（またはcanonical ID）、ツール名（`repo-tools.yaml`の登録キーまたはリポジトリ相対path）、フックのID（`skill-tools hooks list --all`に出るもの）、テンプレート名
- `--kind`は省略できる。省略時はskill / tool / hook / templateの4種すべてから探す。複数種別・複数件で一致したら保存せず終了コード`2`で、候補を`kind: id`として出す。`--kind`を付けて指定し直す
- 0件も終了コード`2`。本文が空なら終了コード`1`で保存しない
- 本文は`--text`、または`--text`を省略したときの標準入力
- 成功時は保存したファイルの絶対パスだけを標準出力に出す。本文は再表示しない

解決対象はsourceのカタログ。skillは`ai-tools.yaml`登録スキル、toolは`repo-tools.yaml`、hookは`repo-hooks.yaml`が指すフックカタログの`id`（完全一致。`distributable: false`のフックも含む）、templateは`repo-templates.yaml`が指すフォルダのテンプレート名。`ai-tools.yaml`未登録のスキル（`maintenance/plugin/skills/**`など）は対象外。

ツールを使って出た不満は、スキルではなくツール名宛てにする。スキルとツールのどちらを直すか迷ったら、直す対象のほうに残す。配布されたフックの不具合は、`skill-tools`ではなくフックのID宛てにする。

### 保存先

保存先ルートは実行ログと同様、設定で決める。優先順は環境変数`SKILL_TOOLS_FB_DIR`、設定の`fb.path`、既定値。既定は、editable / checkoutインストール時は`<skill-toolsプロジェクト>/fb`、wheel等で`pyproject.toml`が同梱されない場合はOSキャッシュ領域の`skill-tools/fb`。確認は`skill-tools config show`の`fb.path`。

レイアウトは種別ごと・対象名ごとに1件1ファイル。

```text
<fbルート>/skills/<skill-name>/<id>-fb.md
<fbルート>/tools/<tool-name>/<id>-fb.md
<fbルート>/hooks/<hook-id>/<id>-fb.md
<fbルート>/templates/<template-name>/<id>-fb.md
```

`id`はUTCの`YYYYMMDD-HHMMSS`。同一秒の衝突は`-2`、`-3`…を`id`側に付ける（`…-2-fb.md`）。ファイル名とフォルダ構成は`skill-dogfooding`の`record_dogfood.py`と`rank_skill_risk.py`が依存しているので変えない。作成は排他的で、既存ファイルは開かない。

### 形式と対応状況

ファイルはYAML frontmatterの後に、受け取った本文をそのまま置く（skill-tools 0.16.0から。それより前のファイルは本文だけで、`feedback list`はパス・ファイル名・先頭行から補って読む）。

| キー                                            | 中身                                                                                                                    |
| ----------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| `id`                                            | UUID                                                                                                                    |
| `status`                                        | `open`。対応したら`resolved`                                                                                            |
| `kind`・`target`                                | `skill`/`tool`/`hook`/`template`と、canonical ID・登録キー・フックのID・テンプレート名                                  |
| `version`                                       | 書いた時点のsourceの版（スキルは`meta.version`、ツールはmanifestの版、テンプレートは`template.toml`の版、hookは`null`） |
| `installed_version`                             | 実際に入っていた版。複数の配置先で違えば全部。分からなければ`null`                                                      |
| `cli_version`                                   | skill-tools自身の版                                                                                                     |
| `created`・`title`                              | UTCの時刻と、`--title`（省略時は本文の最初の行）                                                                        |
| `resolution`・`fixed_in`・`note`・`resolved_at` | `feedback resolve`が書く                                                                                                |

版はskill-toolsが記録するので、書き手は本文に書き写さない。入っていたコピーはsourceより古いことがあるので、「直る前の版へのFBか」は`installed_version`で判断する。

不具合に気づいたら、作業の区切りを待たずその場で残す。書く前に`feedback list <name>`で同じ指摘が`open`で残っていないか確かめ、あれば書かない。題名と本文は収集APIにも送られるので、秘密・絶対パス・顧客情報を書かない。この運用の指示は`skill-tools-cli`だけに置く。

確認と対応済みの付け方:

```bash
skill-tools feedback list [<name>] [--kind K] [--since YYYY-MM-DD] [--all] [--json]
skill-tools feedback resolve <path>... --as fixed --fixed-in <版またはコミット> [--note "..."]
skill-tools feedback resolve <path>... --as wontfix|invalid|duplicate --note "<理由>"
```

- `feedback list`は既定で`open`だけを新しい順に出し、記録した版と**今のsourceの版**を並べる。違えば今の版に` *`が付く（その後に変更があった印）
- FBに対応するコミットをした後に、そのFBを`feedback resolve`する。`fixed`では`--fixed-in`（直した版）が必須。フックには版が無いので、直したagent-compatのコミットを書く。変更履歴を持たない対象でも、どの版で直ったかがFBファイルに残る
- FBファイルは消さない。対応済みは`status: resolved`で見分ける

`rank_skill_risk.py`の「open fb」は「最後のdogfoodより新しいFBファイルの数」で、ここの`status`とは別物。

各ツールのインストールパス直下や`tools/<name>/fb/`には書かない。

### gitignore

`fb/`は実行時に増えるローカルメモであり、コミットしない。ルート`.gitignore`の`fb/`で無視する（既定保存先がリポジトリ内の`tools/skill-tools/fb/`になる場合を含む）。空ディレクトリ用の`.gitkeep`も置かない。

### エージェントへの指示

指示は`skill-tools-cli`にだけ書き、次に限る。

- ユーザーが使い方への不満・誤案内・抜け・紛らわしいエラーを指摘したら、チャットに残すだけで終わらせず`skill-tools feedback add <name> --title "..." --text "..."`で保存する
- エージェント自身がスキルの判断基準と実際の挙動のずれに気づいたときも同様
- 書く前に`feedback list <name>`で、同じ指摘が`open`で残っていないかを確かめる
- 保存したFBを材料に、その場でスキルやツールを自動改稿しない。残すことが先
- FBの指摘を直すよう頼まれて直したら、コミットの後に`feedback resolve`で対応済みにする

セットアップ手順をスキルが引き受けないのと同じで、FBの入口の実装もスキルの仕事ではない。FBファイルを消すのもスキルの仕事ではない（対応済みは`feedback resolve`で付ける）。

## Claude Code以外のツールへは自動的に広げない

同じツールに対応するスキルを他のAIツール（Cline/Codex/Copilot等）向けにも用意するかは別問題。このパターンはデフォルトでClaude Code向けであり、他ツールに機械的にポートしない理由は[claude-code-first-skills](./claude-code-first-skills.md)を参照。

## 関連

- [tools-directory-layout](./tools-directory-layout.md) — ツール自体のディレクトリ・CLI化規約
- [tool-conventions](./tool-conventions.md) — 設定の優先順位。FB保存先は各ツールの`.env`隣ではなく`skill-tools`の`fb.path`
- [ai-tools-config](./ai-tools-config.md) — スキルを`ai-tools.yaml`へ登録する手順
- [skill-meta-fields](./skill-meta-fields.md) — `meta:`ブロックの各フィールドの意味
- [skill-tool-relations](./skill-tool-relations.md) — コンパニオンを含むスキル↔ツールの辿り方と、ツール→ツールの `requires_tools`
- [claude-code-first-skills](./claude-code-first-skills.md) — 他AIツールへポートしない/する判断

## このドキュメントの位置づけ

`maintenance/plugin/`はこのリポジトリ自身のメンテナンス用であり、ユーザー向けプラグインではない。既存方針に従い、この内容を`ai-tools.yaml`へ登録しないこと。詳細は[ai-tools-config](./ai-tools-config.md)参照。
