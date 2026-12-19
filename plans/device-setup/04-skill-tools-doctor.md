---
type: Plan Step
status: implementing-done
---

# Step 4: `skill-tools doctor` と導入時の警告

## やること

`registry/device-setup.yaml` を読み、端末の設定の不足を一覧にする `skill-tools doctor` を足す。`skills install`・`hooks install`・`tools install` の最後には、入れたものに関係する不足だけを警告する。

### 表示する状態

| 状態      | 意味                                                           | `--exit-code` で失敗 |
| --------- | -------------------------------------------------------------- | -------------------- |
| `ok`      | 確かめられた                                                   | いいえ               |
| `missing` | 足りない、または値が古い。直し方と手順の場所を続けて出す       | 必須の項目だけ       |
| `manual`  | 自動では確かめられない。確かめ方を出す                         | いいえ               |
| `skipped` | この端末の設定で外した。理由を出す                             | いいえ               |
| `n/a`     | 条件に当たらない（OS が違う、そのツールを入れていない）        | いいえ               |
| `unknown` | 設定ファイルが壊れている、source が GitHub で clone が無いなど | 必須の項目だけ       |

既定は `missing`・`manual`・`unknown` と件数だけを出し、`--all` で全部、`--json` で機械向けに出す。必須の不足があるときの終了コードは `status --exit-code` と同じ `5`。

### 端末側の設定

グローバルの `skill-tools.yaml` に `doctor.profile`（`owner` なら作者の基盤も調べる）と `doctor.skip`（項目の `id` と理由）を足す。`--config` や `SKILL_TOOLS_CONFIG` を使っても、`doctor` だけは常にグローバル設定から読む。理由の無い `skip` はエラー、一覧に無い `id` は警告にする。

## 読むべきファイル・実行推奨Grep

**同じ形のコマンドに合わせるため（優先度: 高）**

- 読む: `tools/skill-tools/AGENTS.md`、`tools/skill-tools/docs/safety.md` の「終了コード」
- 読む: `tools/skill-tools/skill_tools/cli/status_cmd.py`・`cli/__init__.py` — 読み取り専用の単独コマンドの作り、ヘルプ、登録
- 読む: `tools/skill-tools/skill_tools/config/`（`model.py`・`parse.py`・`load.py`）— 設定キーの足し方、グローバル専用キーと未知のキーの扱い
- 読む: `tools/skill-tools/skill_tools/registry.py`・`repo_tools/load.py` — source から `registry/` を読む形

**導入時の警告を足すため（優先度: 中）**

- 読む: `tools/skill-tools/skill_tools/hooks/install.py` の `select_install_targets` — 既存の警告
- 読む: `tools/skill-tools/skill_tools/cli/skills_install.py`・`skills_sync.py`・`hooks.py`・`tools_cmd.py` — 出力の場所
- 読む: `tools/skill-tools/skill_tools/workflows/__init__.py` — スキルの `requires_*` を読む処理

## 触るファイル

### 新規

- `tools/skill-tools/skill_tools/device_setup/` — yaml の読み込みと、チェックの実行
- `tools/skill-tools/skill_tools/cli/doctor_cmd.py`
- `tools/skill-tools/docs/doctor.md`
- `tools/skill-tools/tests/test_device_setup.py`・`test_doctor_cmd.py`

### 変更

- `tools/skill-tools/skill_tools/cli/__init__.py`、`config/` の 3 ファイル、導入コマンドの各ファイル
- `tools/skill-tools/README.md`・`docs/configuration.md`・`docs/safety.md`・`docs/cli-reference.md`（生成）・`CHANGELOG.md`・`pyproject.toml`・`skill-tools.yaml.example`
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md` — doctor の使いどころ
- `maintenance/docs/skill-tools-contract.md` — 新しい入力ファイル

## 決定事項・注意点／落とし穴

| 決定                                                                               | 理由                                                                                 |
| ---------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------ |
| 何も書かず、ネットワークにも出ない。疎通の確認は、打つコマンドを表示する           | どの端末でもすぐ終わり、自動実行しても安全                                           |
| 値は、必須かどうかに関係なく表示しない。期待値と違うときもキー名だけを出す         | 設定ファイルには秘密が混ざる。`config_match` の対象に誤って秘密を書いても漏れない    |
| 導入時の警告は標準エラーに出し、終了コードを変えない                               | 設定は導入の後でもできる。既存のスクリプトを壊さない                                 |
| スキルの警告は、`requires_repo_tools` のツールと `requires_env` から引く           | 関係は既にスキルが宣言している。新しい対応表を作らない                               |
| `device-setup.yaml` の知らないチェックの種類は `unknown` にして続ける              | 一覧だけが先に新しくなっても、古い skill-tools が止まらない                          |
| source に `device-setup.yaml` が無ければその旨を出す。`--exit-code` では失敗にする | clone が古い端末が、何も調べずに合格するのを防ぐ                                     |
| `owner` の項目は local の clone が要る。source が GitHub なら `unknown` で失敗     | infra の `.env` と実行記録は clone の中にある。第三者は `owner` でないので影響しない |
| 結果には、調べなかった項目の件数（`owner` でない、`skip`）を必ず出す               | `doctor.profile` の書き忘れに気づけるようにする                                      |

注意点:

- 環境変数は起動元で違う。VS Code から起動した AI には見えるのに端末からは見えない、またはその逆がある。`env` の結果には、どこで見つけたか（プロセス・Claude Code の設定）を出す。
- `checkout` の項目は source が local のときだけ調べ、GitHub なら `n/a` にする。
- フックが使う `python3` は doctor から見えるものと違うことがある（macOS の `/usr/bin/python3` は 3.9）。見つけた実行ファイルのパスを結果に出す。
- WSL と Windows は別の端末として扱い、互いのホームを見に行かない。WSL の PATH には Windows 側が連結されるので、`/mnt/` の下で見つかったコマンドは「ある」と数えない（Codex などの誤判定になる）。
- `claude_env` は管理者設定と `~/.claude/settings.json` のどちらにあっても `ok` にし、見つけた場所を出す。両方にあれば管理者設定の値で判定する。管理者設定が読めないときは `unknown` にする。
- `codex_trust` は `~/.codex/hooks.json` の `<絶対パス>:<イベントの snake_case>:<グループ番号>:<フック番号>` が `config.toml` の `[hooks.state]` にあるかを見る。分かるのは記録の有無だけで、登録を変えた後の古い信頼は見分けられない。その旨を結果に添える。
- `tav`・`gdevdocs`・`azspeech`・`imagegen` は、環境変数が空文字でも設定ファイルより優先する。変数があって空なら、設定ファイルにキーがあっても不足とする。
- `doctor.skip` を書いた `skill-tools.yaml` を古い skill-tools が読むと、未知のキーとして設定を読む全コマンドがエラーで止まる。配る順番（先に skill-tools、後で設定）を Step 5 の依頼文に書く。
- editable で入れた skill-tools は、`uv tool list` の版が古いまま中身だけ新しい（`mac` は表示が 0.6.3、実体は 0.20.0）。版は `skill-tools --version` で見る。

- yaml の形式とチェックの種類は [maintenance/docs/device-setup.md](../../maintenance/docs/device-setup.md)、検証の実装は `maintenance/scripts/plugin_meta/util/device_setup_config.py`。skill-tools はこれを import できないので、読み込みは自分で持つ。
- `when.note` は機械で判定できない条件。`note` のある項目が不足しても既定の一覧には出さず、件数だけを出して `--all` で見せる。使わない仕組みの設定で一覧が埋まるのを防ぐ。
- `file` はフォルダ（`.app`・`.codegraph`）も「ある」とする。`config_key`・`recent` のキーは `.` で入れ子をたどる（`otel.exporter.otlp-http.headers.Authorization` など）。
- source が GitHub のとき、`any_of` の中のリポジトリ相対のファイル（`tools/llm/aim/.env`）は満たさない選択肢として扱い、項目全体を `unknown` にしない。
- `skill-tools-config` は `%APPDATA%`・`XDG_CONFIG_HOME` を変えた端末では yaml のパスと一致しない。この項目だけは、実際に読んだグローバル設定の場所で判定する。

## 実行中に判明した変更

- Step 2 で決まった形式に合わせ、`when.note`・`any_of`・キーの書き方・skill-tools 自身の設定の判定を「注意点」に足した。
- Step 1 の結果で、`claude_env`・`codex_trust` の判定、WSL の PATH、空の環境変数の扱いを「注意点」に足した。

- 実装時の変更（理由は [progress/04-implementation-notes.md](progress/04-implementation-notes.md)）:
  - 疎通の確認コマンドは doctor に出さず、各項目の `doc` の手順に任せた。
  - source が GitHub のときは、一覧の取得にだけネットワークを使う。
  - `tools/` のコミットは 3 つに分けず 1 つにした。

## ルール更新ポイント

- `maintenance/docs/skill-tools-contract.md` — 「入力契約」に `device-setup.yaml` を足す
- `maintenance/docs/device-setup.md`（Step 2 で新規）— チェックの種類を増やすときは skill-tools を先に出すこと

## 進め方

- **実行主体**: メインのエージェントか、`tools/` を担当するサブエージェント 1 つ。
- **TODO化**: 「読み込みとチェック」「`doctor` コマンドと `doctor.skip`」「導入時の警告」の 3 コミット（`tools/` の中）と、`maintenance/docs/` の更新とポインタの 1 コミット（アンブレラ）。版はマイナーを上げる。
- 確認: 一時的なホームで各状態のテスト。秘密の見本を入れた設定で、通常・`--json`・エラーのどの出力にも値が出ないこと。`mac` の実機で、今の不足（ai-logs の Claude と Codex・agent-log-archive・agent-mailbox・Codex の `agent_mailbox` の信頼）がすべて `missing` になること。
