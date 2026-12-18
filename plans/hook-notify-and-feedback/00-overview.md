---
type: Plan
status: implementing-in-progress
---

## 実装ステータス

- [x] [01-claude-notify-duplicate.md](01-claude-notify-duplicate.md) — Claude の `notify` フックが質問・プラン承認で二重に投稿し、macOS で通知が消える不具合を直す
- [ ] [02-feedback-hook-kind.md](02-feedback-hook-kind.md) — `skill-tools feedback` の宛先にフックを加える

# notify フックの二重通知と、フック宛ての FB 実装プラン - 概要

## 要件

- macOS の Claude Code で AskUserQuestion が出ると「❓ 質問」の通知が 1 件表示され、回答すると消える。ExitPlanMode の「📋 プラン承認待ち」も 1 件だけ出す。Bash などの「🔐 許可待ち」は今までどおり出る。
- `skill-tools feedback add notify --text "..."` でフック宛てに保存され、保存先のパスが表示される。同名のスキル・ツール・workflow があるときは、今までどおり候補を出して終了コード 2 で止まる。

元の FB は `tools/skill-tools/fb/tools/skill-tools/20261218-151645-fb.md`（gitignore 対象で、書いた端末にだけある）。必要な内容は各ステップに写してある。

### FB の記述と今のコードの違い

2 件目の FB は skill-tools 0.18.0 より前のコマンド名で書かれている。次のように読み替える。

| FB の記述                                       | 今（0.18.2）                                                                  |
| ----------------------------------------------- | ----------------------------------------------------------------------------- |
| `skill-tools --fb NAME --fb-kind K --fb-text T` | `skill-tools feedback add NAME --kind K --text T`                             |
| `skill_tools/cli/fb_cmd.py`                     | `skill_tools/cli/feedback_cmd.py`                                             |
| `docs/commands.md` の説明を合わせる             | 廃止済み。正本は各コマンドの `--help`、一覧は生成物の `docs/cli-reference.md` |

宛先が skill / tool / workflow の 3 種だけなのは今も同じ。旧名のエイリアスは復活させない。

## 実装ステップ

1. [01-claude-notify-duplicate.md](01-claude-notify-duplicate.md) — agent-compat サブモジュール。実機で困っている不具合なので先に直す
2. [02-feedback-hook-kind.md](02-feedback-hook-kind.md) — tools サブモジュールとアンブレラの docs

2 つに依存関係は無く、逆順でも並行でも進められる。

## 主要な決定事項

| 決定                                                                                       | 理由                                                                                                                             |
| ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| 二重投稿は Claude アダプタの `build_notification()` で止める。`hook.yaml` の登録は変えない | 登録は肯定の matcher しか使っておらず、「この 2 ツール以外」を書くには否定の正規表現が要る。アダプタなら単体テストで確かめられる |
| `PreToolUse` の側を残す                                                                    | 質問文・プラン承認という具体的な文言を持つのは `PreToolUse` の側だけ                                                             |
| フックを第 4 の種別 `hook`（保存先 `fb/hooks/<フック ID>/`）にする                         | 既存の「種別ごとのカタログ・フォルダ」にそのまま乗り、別の対象の FB に紛れない                                                   |
| フックの版は記録しない（`null`）                                                           | フックカタログに版が無い。workflow と同じ扱い                                                                                    |

## 変更/新規ファイル一覧

### 新規

- なし

### 変更

- agent-compat（Step1）: `hooks/agent-tooling/` の `agent_tooling/adapters/claude/notify.py`、`tests/test_notify_adapters.py`、`agent_tooling/hooks/AGENTS.md`、`agent_tooling/notify/AGENTS.md`、生成物 `agent_tooling/hooks/generated/`。Codex でも二重発火すると分かったときだけ `agent_tooling/adapters/codex/notify.py`
- tools（Step2）: `skill-tools/` の `skill_tools/feedback/`・`skill_tools/cli/feedback_cmd.py`・テスト・docs・`pyproject.toml`・`CHANGELOG.md`、`_plugin/my-tools/skills/skill-tools-cli/`
- アンブレラ（Step2）: `maintenance/docs/tool-companion-skills.md`・`maintenance/docs/index.md`、`plans/skill-tools-telemetry/04-telemetry-client.md`
- アンブレラ（両方）: サブモジュールのポインタと、pre-commit が作り直す生成物

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`（Step1）: Claude の `PermissionRequest` から除くツールと理由
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`（Step1）: 同じ identifier を同時に投稿しない制約
- `maintenance/docs/tool-companion-skills.md`（Step2）: FB の種別・保存先・版の扱い
- `tools/_plugin/my-tools/skills/skill-tools-cli/SKILL.md`（Step2）: フック宛ての FB の使いどころ

## 進め方

- **実行主体**: メインエージェント。どちらも変更が小さく、委任しない。macOS の通知の目視と、ホーム配下の更新の承認はユーザーが行う。
- **TODO化**: 各ステップの「進め方」の項目を使う。コミットはサブモジュールの中 → アンブレラのポインタ更新の順（`maintenance/plugin/skills/committing/SKILL.md`）。
- 着手前に `uv run plans/snapshot_plan.py plans/hook-notify-and-feedback` で初版を凍結する。
