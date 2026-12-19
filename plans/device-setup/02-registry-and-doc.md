---
type: Plan Step
status: implementing-done
---

# Step 2: 正本の yaml・文書・書き漏れの検査

## やること

[Step 1 の「調査結果」](01-research-setup-inventory.md#調査結果)の表（必須 8 項目・任意・設定不要）を `registry/device-setup.yaml` に書き、そこから `docs/integrations/device-setup.md` の表を生成する。このリポジトリに足したものが一覧から漏れたら、pre-commit と CI で止める。

### 1 項目に書くこと

| キー      | 内容                                                                                             |
| --------- | ------------------------------------------------------------------------------------------------ |
| `id`      | `ai-logs-claude` など。端末側の `skip` から参照するので、後から変えない                          |
| `title`   | 1 行の説明                                                                                       |
| `why`     | 設定しないと何が起きるか                                                                         |
| `level`   | `required`／`optional`                                                                           |
| `scope`   | `device`（端末に 1 回）／`checkout`（clone ごと）                                                |
| `profile` | `owner` なら作者の端末だけの項目。省略時は誰にでも当てはまる                                     |
| `when`    | 要る条件。OS、PATH にあるコマンド名、`--global` で入れたスキル・フック。省略時は常に要る         |
| `checks`  | 確かめ方（下の種類だけ）。すべて満たせば OK。代わりになるものは「どれか 1 つ」としてまとめられる |
| `fix`     | 直すコマンドか操作。表示するだけで実行しない                                                     |
| `by_user` | 秘密の入力やログインがあり、AI に任せられない項目                                                |
| `doc`     | 手順の場所（リポジトリ相対）                                                                     |
| `covers`  | この項目が受け持つツール・フック・infra のフォルダ・環境変数                                     |

### チェックの種類

| 種類           | 見るもの                                                                                                     |
| -------------- | ------------------------------------------------------------------------------------------------------------ |
| `env`          | 環境変数が空でない（Claude Code の `settings.json` の `env` も見る）                                         |
| `file`         | ファイルがある                                                                                               |
| `config_key`   | TOML・JSON・YAML・`.env` のキーが空でない                                                                    |
| `config_match` | 秘密でない値が期待どおり（プロトコルやポートの古い設定を見つける）                                           |
| `command`      | PATH にある。必要なら最低の版                                                                                |
| `recent`       | JSON に記録された時刻が指定の日数以内。複数あるときは「どれか」か「全部」を選ぶ                              |
| `claude_env`   | Claude Code の `env` のキーの有無と、秘密でない値の形。管理者設定と `~/.claude/settings.json` を合わせて見る |
| `codex_trust`  | `~/.codex/hooks.json` の各フックに、`config.toml` の信頼の記録がある                                         |
| `manual`       | 自動では確かめられない。確かめ方の文だけを出す                                                               |

## 読むべきファイル・実行推奨Grep

**既存の SSOT・生成・検査の形に合わせるため（優先度: 高）**

- 読む: `registry/local-configs.yaml`、`maintenance/scripts/check/check_local_configs.py` とそのテスト — 宣言と検査の形
- 読む: `maintenance/scripts/plugin_meta/generate/generate_readme_tools_section.py` — 目印の間だけを置き換える生成
- 読む: `maintenance/scripts/precommit/__main__.py`、`.github/workflows/umbrella-check.yml` — 組み込む場所
- 読む: `maintenance/docs/repo-ssot-pattern.md`、`docs/AGENTS.md` — 文書の規約（OKF）

**対象を機械的に集めるため（優先度: 中）**

- 読む: `maintenance/scripts/skill/util/` — 登録済みスキルの frontmatter と `repo-tools.yaml` の読み取り
- Grep: `requires_env:` を `skills/plugins`・`tools/_plugin`・`agent-compat/_plugin`・`workflow/_plugin` の `SKILL.md` で

## 触るファイル

### 新規

- `registry/device-setup.yaml` — 正本。冒頭のコメントに書き方と検査の場所
- `docs/integrations/device-setup.md` — 手書きの導入（読み手・進め方・責任の分け方）と、生成する表
- `maintenance/scripts/plugin_meta/generate/generate_device_setup_doc.py` — 表の生成
- `maintenance/scripts/check/check_device_setup.py` — 形式と書き漏れの検査
- `maintenance/scripts/tests/test_check_device_setup.py`・`test_generate_device_setup_doc.py`
- `maintenance/docs/device-setup.md` — 保守者向けの規約

### 変更

- `maintenance/scripts/precommit/__main__.py`・`maintenance/scripts/justfile`・`.github/workflows/umbrella-check.yml` — 生成と検査を足す
- `docs/integrations/index.md`・`docs/integrations/cli-tools.md`・`README.md` — 入口のリンク
- `AGENTS.md`・`maintenance/docs/repo-ssot-pattern.md`・`maintenance/docs/index.md`
- `requires_env` が不正確な `SKILL.md`（環境変数でない値を除く。`meta.version` も上げる）

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                 | 理由                                                                         |
| ------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------- |
| 検査の対象は、`infra/` の各フォルダ・登録済みツール・配布するフック・スキルの `requires_env`・`registry/local-configs.yaml` の各項目 | `workflow/`・`mcps/` の設定は `local-configs.yaml` にだけ現れる              |
| 導入済みのツールは、yaml に書いたコマンド名が PATH にあるかで判定する                                                                | `tools install` は導入を記録しない。登録名と実行ファイル名が同じとも限らない |
| スキル・フックは `--global` の導入記録だけを見る                                                                                     | 端末の設定を調べるのが目的。プロジェクトごとの導入は導入時の警告で拾う       |
| 対象はどれかの `covers` か、設定不要の一覧（理由つき）のどちらかに必ず載せる                                                         | 「書き忘れ」と「要らない」を区別する                                         |
| スキルの `requires_env` の形は変えず、必須・任意は `device-setup.yaml` 側で決める                                                    | 必須・任意を 2 か所に書かない。約 30 件の frontmatter の書き換えも避けられる |
| 文書の表は「項目・要る端末・無いとどうなるか・直し方・手順」だけにする                                                               | 読み手は設定する人。チェックの細部は doctor が持つ                           |
| 送信先の期待値は、IP を書かずに形（`https`・ポート・末尾のパス）で書く                                                               | 公開リポジトリに基盤のアドレスを載せない                                     |
| `recent` は調べるキーを列挙する（アーカイブは 6 ツール）。記録が無いキーは不足とする                                                 | 記録にあるキーだけを見ると、一度も成功していないツールを見落とす             |
| ルート直下に旧版向けのコピーを作らない                                                                                               | 古い skill-tools はこのファイルを読まない                                    |

注意点:

- 未取得のサブモジュールは検査から除く。`check_local_configs.py` は今これを誤検知する（修正は [precommit-followups の Step 4](../precommit-followups/04-local-configs-deinit.md)、未着手）ので、そのまま手本にしない。先に修正が入っていれば、その判定関数を使う。
- IP アドレス・URL・アカウント名は yaml と文書に書かない（公開リポジトリ）。期待値に書くのは `http/protobuf` やポート番号など、既に公開している仕様だけにする。
- パスは `~` とリポジトリ相対の 2 通りだけを許す。管理者設定は OS ごとの絶対パスになるので、yaml に書かず `claude_env` の実装が持つ。
- `agent-mailbox` の `url` と `token` は、両方とも環境変数か両方とも設定ファイルでないと CLI がエラーにする。「どれか 1 つ」は、キーごとではなく 3 つの組で書く。
- `requires_env` の修正対象: `CLAUDE_SKILL_DIR` を外す（`github-agentic-workflows`・`codex-cli-docs`）、環境変数でない値を外す（`skill-group`・`cline-cli-use`）。`aim2-cli` は `none` だが使うプロバイダのキーが要るので、足すかを決める。変数ごとの分類は [progress/01-research-results.md](progress/01-research-results.md#環境変数の分類)。

## 実行中に判明した変更

- Step 1 の結果で、チェックの種類に `claude_env`・`codex_trust` を足し、「決定事項」「注意点」に期待値の書き方と `requires_env` の修正対象を足した。

## 計画との差分

- `when` は、`os`・`any`（コマンド・スキル・フックのどれか）・`note`（機械で判定できない条件の文。任意の項目だけ）に分けた。`workflow`・MCP の項目は「使うかどうか」を機械で判定できないため。
- 期待値は `equals` と `url`（scheme・port・path）だけにし、正規表現は書けなくした。組で満たすものは `any_of` の中に `all_of` を書く。
- `checkout-*`・`workflow-*`・`mcps-*` は、確かめ方が別なので個別の `id` に分けた。
- 「yaml と検査」「文書の生成」は、pre-commit・CI・justfile への組み込みが同じ行に重なるので 1 コミットにした。
- `aim2-cli` の `requires_env` は、見本の既定モデルが使う `OPENROUTER_API_KEY` だけを足した。
- `registry/device-setup.yaml` に書く形式の正本は [maintenance/docs/device-setup.md](../../maintenance/docs/device-setup.md)。

確認したこと: `infra/` に仮のフォルダを足すと検査が落ちる。生成を 2 回続けても差分が出ない。実機での doctor の判定は Step 4・5 で見る。

## ルール更新ポイント

- `AGENTS.md` の「AIツール/プラグイン設定のSSOT」と `README.md` の「リポジトリ運用」— SSOT yaml の一覧に `device-setup` を足す。「Behaviour」に、端末側の設定が要るものを足したときの規則を 1 行足す
- `maintenance/docs/device-setup.md`（新規）— 項目の書き方、必須・任意の基準、`id` を変えないこと
- `workflow/AGENTS.md`・`mcps/AGENTS.md` — ローカル設定を足したら `registry/device-setup.yaml` も直す
- `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — ツール・スキルを足すときの確認に 1 行

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「yaml と検査」「文書の生成」「規約と入口のリンク」の 3 コミット。スキルの `requires_env` の修正は、サブモジュール側で別にコミットする。
- 確認: 使っていないフォルダ名を `infra/` に仮に足して検査が落ちること、生成をもう一度実行して差分が出ないこと。
