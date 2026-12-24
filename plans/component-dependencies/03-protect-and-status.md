---
type: Plan Step
---

# Step 3: 必要な部品を消さず、不足を示す

## やること

- 入っているスキルの必須を計算する共通部分と、設定 `needs.skip` を作る。
- **`status`**: 不足を `needs-missing` として、必要とするスキルの名前と直すコマンドとともに出す。
- **`skills sync`**: `install_skills` のスキルが必須とするスキルを、無ければ入れ、あれば消さない。必須のフックの不足は知らせる。
- **`hooks sync`**: `hooks.install` に無くても、入っているスキルが必須とするフックは消さない。
- **`skills remove`・`hooks remove`**: 必要とするスキルが残っていれば、警告して消す。
- **`skills update`**: 新しい版で必須が増えて不足していれば知らせる。

## 読むべきファイル・実行推奨Grep

**意図しない削除を防ぐため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/skills_sync.py`（`wanted`・`removals`・`_check_locked`）、`cli/hooks.py`（`_command_hooks_sync`）

**既存の形に合わせるため（優先度: 高）**

- 読む: `tools/skill-tools/skill_tools/cli/status_cmd.py`（`EntryStatus`・`needs_attention`・`--offline`）、`cli/skills_manage.py`（`_plan_remove`）
- 読む: `tools/skill-tools/skill_tools/config/{model,parse,load}.py` — `doctor.skip` の読み方と、`--config` が合成されないこと
- 読む: `tools/skill-tools/AGENTS.md`・`docs/safety.md`

## 触るファイル

### 新規

- `tools/skill-tools/docs/needs.md`・`tests/test_needs.py`

### 変更

- `tools/skill-tools/skill_tools/needs/`・`catalog/__init__.py`・`models.py`（`SkillRecord` に必須を持たせる）
- `tools/skill-tools/skill_tools/cli/{status_cmd,skills_sync,skills_manage,skills_update,hooks,config_cmd}.py`・`config/{model,parse,load}.py`
- `tools/skill-tools/tests/` — `test_status_cmd.py`・`test_skills_sync.py`・`test_hooks_sync.py`・`test_hooks_update_remove.py`・`test_config.py`・`test_lockfile.py`
- `tools/skill-tools/` の `skill-tools.yaml.example`・`docs/{configuration,hooks,lockfile}.md`・`AGENTS.md`・`CHANGELOG.md`・`pyproject.toml`、スキル `skill-tools-cli`

## 決定事項・注意点／落とし穴

- **入っているスキルの必須は、常に入っている `SKILL.md` から読む。** `--offline` でも `remove` でも同じ結果になり、source を読まない契約を守れる。まだ入っていないスキルの必須だけを source から読む。
- 「入っている」とみなすのは、同じ範囲で管理しているもの、同じ配置先にある管理外の同名スキル、ユーザー全体に入っているもの。二重に入れるとエージェントが両方を読むため。
- 必須のフックは、そのスキルの配置先にあたるエージェントで見る。フックがそのエージェントに対応していなければ、不足に数えない（`task_tracker_session` は Claude 専用）。
- 配置先とエージェントの対応は、target 名がエージェント名ならそれ、既定の `.claude/skills` なら `claude`、どちらでもなければ `hooks.default_agents`。
- `skills sync` がフックを入れないのは、`--all-projects` で多数の設定ファイルを一度に書き換えないため。
- `skills sync` は `install_skills` が空なら、今までどおりエラーにする。
- `skills sync --locked` は、必須を足した後の一覧と lock を比べる。古い lock と合わないときの直し方をエラーに含める。
- `remove` は止めない。止めると消す順番に縛られる。
- `needs.skip` は知らない設定キーなので、古い skill-tools はこれを含む設定で止まる。`docs/configuration.md` に、先に更新するよう書く。このリポジトリの `just hooks-install` は `--config` を使うので、`skill-tools.yaml` の `needs.skip` は効かないことも書く。

## ルール更新ポイント

- `docs/needs.md` に、満たしているとみなす条件・操作ごとの扱い・`needs.skip` を書き、`tools/skill-tools/AGENTS.md` からリンクする。

## 作業単位

- [x] 計算の共通部分・`needs.skip`・`status`
- [x] `skills sync`・`hooks sync`
- [x] `remove`・`update`。アンブレラでポインタを更新する

## 進め方

- **実行主体**: メイン。
- 検証: 循環・多段・管理外・ユーザー全体・`skip` をテストする。このリポジトリで `skills sync --dry-run` と、`.claude/skill-tools.hooks.yaml` を使う `hooks sync --dry-run` を実行し、意図しない追加と削除が無い。

## 計画との差分

- フックの対応エージェントは source のカタログにしか無いので、`status --offline` では対応していないエージェントの分も不足に出る。隠すと本当の不足を見落とすため。`needs.skip` で消せる。
- 必須を調べるのは、管理しているスキルだけ。手で置いたスキルが必要とする部品は見ない。
- `skills sync --locked` は、必須のスキルがユーザー全体にある端末でも、lock にあれば入れる。端末ごとに結果が変わると lock と合わなくなるため。
- `skills sync` は、ディレクトリごと消えたスキルの必須を source から読む。読めないと、必要なスキルを一覧に無いものとして消すため。
- 概要の表に合わせ、`hooks update` でも不足を知らせる。`templates update` は Step 5 で行う。
- 共通部分は `needs/check.py`・`needs/closure.py`、警告の文言は `cli/needs_notice.py`。Step 4 の `skills install` は `wanted_with_needs` を使える。
- `skill-tools-contract.md` への `needs_*` の記載は、読み始めたこのステップで済ませた。
- 作業単位は 1 つのコミットにまとめた。
