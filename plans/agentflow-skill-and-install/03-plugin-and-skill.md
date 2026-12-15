---
type: Plan Step
status: implementing-done
---

# Step 3: プラグイン `workflow-tools` とスキル `agentflow-cli`

## やること

`workflow/_plugin/workflow-tools` を作り、`agentflow` の選び方・安全な動かし方・結果の読み方を教えるスキル `agentflow-cli` を書いて、マーケットプレイス・カタログに登録する。

## 読むべきファイル・実行推奨Grep

**プラグインとスキルの形を揃えるため（優先度: 高）**

- 読む: `agent-compat/_plugin/agent-compat-tools/` の `plugin.json`・`README.md`・`agent-logs-cli/SKILL.md`・`README.md` — 構成、前提条件の書き方、`meta`
- 読む: `maintenance/docs/tool-companion-skills.md` — スキルに書くこと・書かないこと
- 読む: `skills/plugins/cc-knowledge/skills/writing-skill/SKILL.md` — SKILL.md の書き方

**スキルの中身を確かめるため（優先度: 高）**

- 読む: `workflow/agentflow/AGENTS.md` の「設定とログの場所」「反復ごとのコミット」「反復ごとの検証」「記録の読み方」「他のリポジトリで使う」
- 読む: `workflow/agentflow/src/agentflow/workflows/` の `todo_runner/AGENTS.md`・`todo_detail_runner/AGENTS.md` — 2 つの使い分け、終了条件
- 読む: `workflow/agentflow/config.example.toml` — 上限・モデル・権限の既定

**既存スキルとの重なりを避けるため（優先度: 中）**

- 読む: `workflow/.claude/skills/agentflow-dogfood/SKILL.md` — このリポジトリ専用の改善サイクル

## 触るファイル

### 新規（`workflow/`）

- `_plugin/workflow-tools/.claude-plugin/plugin.json` — `name`・`version: 0.1.0`・`description`
- `_plugin/workflow-tools/README.md` — 収録スキルの表と役割分担
- `_plugin/workflow-tools/skills/agentflow-cli/SKILL.md` — 本文（内容は下の決定事項）
- `_plugin/workflow-tools/skills/agentflow-cli/README.md` — 設計意図と保守（人間向け）
- `_plugin/workflow-tools/skills/CATALOG.md` — 生成物

### 変更（アンブレラ）

- `registry/ai-tools.yaml` — `claude-code` の `plugins` と `readme.plugin_roots`、冒頭コメント
- `maintenance/scripts/plugin_meta/generate/generate_readme_tools_section.py` — `SECTION_INTRO` のプラグイン置き場の列挙
- `maintenance/scripts/skill/query/rank_skill_risk.py` の `TARGET_ROOTS`、`maintenance/skill-risk/volatility.yaml`（`medium`）
- 生成: `.claude-plugin/marketplace.json`・`skill-catalog.json`、`README.md` のツール節、ルートの `ai-tools.yaml`

## 決定事項・注意点／落とし穴

スキルに書くのは、`--help` では分からない次の判断だけにする。

- **使うかどうか**: 今の会話で済む作業には使わない。別セッションで反復させたい、エージェントを切り替えたいときに使う
- **ワークフローの選択**: 動作確認は `minimal_agent`、同じモデルで 1 件ずつ進めるなら `todo_runner`、タスクごとの分割やモデル指定が要るなら `todo_detail_runner`
- **起動前の確認**: 目標・作業フォルダ・モデル・上限をユーザーと決める。API の課金を伴う
- **起動のしかた**: 長くかかるので、バックグラウンドで実行する。`--workdir` は cwd 基準、設定とログは cwd の Git ルート基準
- **結果の読み方**: 終了コードと `stop_reason`。詳細は `agentflow runs list` / `show` で読み、ログを直接 grep しない
- **`--commit` / `--verify` の注意**: `--commit` は `dogfood/` で始まるブランチでだけ起動できる。`--verify` はエージェントが書き換えたコードをユーザーの権限で実行する

| 決定                                                                                                                                                            | 理由                                                                                                                                           |
| --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| スキル名は `agentflow-cli`。description は「任意のリポジトリで agentflow を使う」に絞り、agentflow 自体の改善は対象外と書く。`agentflow-dogfood` 側は変更しない | 両方が見えるセッションで取り違えないため                                                                                                       |
| `workflow/.links.yaml` には足さない                                                                                                                             | `workflow/` での開発は `agentflow/AGENTS.md` と `agentflow-dogfood` で足りる。使いたいときはプラグインか `skill-tools install-skills` で入れる |
| オプション表・設定キー・コアごとの準備は転記せず、`--help` と `agentflow/AGENTS.md`・`config.example.toml` を案内する                                           | 仕様が二重になると古くなる                                                                                                                     |
| `meta` は `requires_repo_tools: agentflow`、`requires_install` は Step2 の `install` と同じ文字列、`status: experimental`                                       | 登録キーとコマンドを揃えると影響範囲の逆引きが効く                                                                                             |
| `requires_env` は `none` とし、必要なキーはコアによって違うと本文に書く                                                                                         | 使うコアが設定次第で決まり、ログイン認証で動くコアもある                                                                                       |

- `agentflow <workflow> --help` は設定が無いと失敗する。スキルでは、コマンドの有無を `agentflow list`（設定を読まない）、設定の有無を `agentflow <workflow> --help` で確かめ、足りなければ `agentflow/AGENTS.md` の手順を案内して止まる。
- 配布先には `workflow/agentflow/` が無い。参照先の文書は相対リンクではなく、リポジトリ（`fdshg693/AI-workflow`）の URL で示す。
- `CATALOG.md` の生成器は `ai-tools.yaml` に載ったプラグインだけを見る。先に作業ツリーの `ai-tools.yaml` を編集し（未コミットのまま）、`just --justfile maintenance/scripts/justfile skills-catalog-md` で作ってから、`workflow/` で `git add` する。新規ファイルなので、フックの `stage_fixed` では入らない。
- 登録した時点で skills-site とマーケットプレイスの公開対象になる。秘密情報・個人のパスを本文に入れない。

## ルール更新ポイント

- `workflow/_plugin/workflow-tools/README.md`（新規）: 「`workflow/` の登録済み CLI が増えたら、別プラグインを作らずここに足す」

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 2 項目。
  1. `workflow/` でプラグインとスキルをコミットする
  2. アンブレラで `ai-tools.yaml`・スクリプト・生成物・`workflow` のポインタ（必要なら `uv.lock`）をコミットする
- **検証**:
  - `skill-tools list-skills` に `agentflow-cli` が出る。一時プロジェクトへ `skill-tools install-skills agentflow-cli --project-dir <一時フォルダ>` で入る
  - `just --justfile maintenance/scripts/justfile skill-tool-impact agentflow` に `agentflow-cli` が出る
  - `uv run pytest maintenance/scripts/tests` と skills-site のテストが通る。サイトのビルドは `OPENROUTER_API_KEY` が要り外部 API を呼ぶので、キーが無ければ CI（`skill-site.yml`）に任せる
  - `workflow/` を cwd にした新しいセッション（`agentflow-dogfood` も見える）で `claude --plugin-dir _plugin/workflow-tools` を使い、「agentflow で TODO を反復実行して」で起動し、agentflow の改善の依頼では起動しないことを見る。実 API を呼ぶ実行は、ユーザーの了承を得てから `minimal_agent` で 1 回だけ行う

## 実行中に判明した変更

- スキルに「作業フォルダに全タスク `done` の `todo.json` が残っていると、新しい目標を渡しても何もせず終了コード 0 で終わる」を足した。`--help` に無く、終了コードだけでは気付けないため。
- 起動の確認は `claude -p`（sonnet、`--tools Skill`）で行い、反復実行の依頼では `agentflow-cli`、改善の依頼では `agentflow-dogfood` が選ばれた。実 API を呼ぶ `minimal_agent` の実行は、ユーザーの了承を得ていないので行っていない。
