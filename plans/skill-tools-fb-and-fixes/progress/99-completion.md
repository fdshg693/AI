# 完了記録

## 完了範囲

Step 1〜7 すべて。Step 7（この環境への適用）はリポジトリのファイルを変えず、gitignore 済みのローカルの状態だけを更新した。

## Step 7 の実施内容（2026-12-16）

| 対象   | 結果                                                                                                                                                                                                                                                                                  |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| CLI    | `uv tool install --force --editable tools/skill-tools`・`"workflow/agentflow[claude]"` で入れ直し。`uv tool list` が skill-tools 0.14.1 → 0.17.4、agentflow 0.1.1 → 0.2.4 になり、`--version` と揃った                                                                                |
| スキル | `update-skills --all-projects` で 5 件更新（drift なし）。グローバルの `skill-tools-cli` 1.2.21 → 1.2.24（`~/.claude`・`~/.gemini` の 2 か所）、`~/C/flow` の `claude-logs-investigate` 1.0.4 → 1.0.6、`~/C/ai_bot-wt/wt1` と `/tmp/claude-1000/...` の `agentflow-cli` 1.0.0 → 1.1.0 |
| フック | `hooks update --all-projects` で 11 件更新（drift なし）。アンブレラと 9 サブモジュールの `stop_alert`、グローバルの `notify`                                                                                                                                                         |

## 検証

- 着手時の `status --all-projects`: 1 missing、16 outdated、1 source-mismatch、56 up-to-date。
- 適用後: 1 missing、1 source-mismatch、72 up-to-date。残る 2 件はどちらも `~/C/ai_bot`（下記）。
- 更新したフック（10 か所の `stop_alert.py`、`~/.claude/hooks/notify.py`）は `python -m py_compile` が通る。実際のフック発火は新しいセッションで確かめる（未確認）。
- `skill-tools fb list` は入れ直した CLI で動き、open の FB 2 件を出した（下記）。

## 計画との差分

- **フックは `skill-tools hooks update --all-projects` 1 回で更新した**。`just sub-agent-hooks-update` は `.claude/skill-tools.hooks.yaml` を持つサブモジュール（experiments・infra・mcps・templates）しか見ず、agent-compat・site・skills・tools・workflow の `stop_alert` が outdated のまま残るため。`--all-projects` は台帳の全スコープとグローバルを含む。
- `~/C/ai_bot` の `web-lookup` は、計画時の `source-mismatch` ではなく `missing`（インストール先のフォルダが無い）になっていた。Step 3 の挙動ではフォルダの無いエントリは `remove-skills` で外せるが、計画どおり別プロジェクトなので触らず、`writing-rules` と合わせてユーザーの判断に残す。

## open のまま残した FB

作業中に書かれた agentflow の FB 2 件は、Step 6 の範囲外で未修正のため `fb resolve` しなかった。

- `tools/skill-tools/fb/tools/agentflow/20261215-161442-fb.md` — `config.example.toml` の例 `cline-pass/minimax-m3` が `model not found` になる
- `tools/skill-tools/fb/tools/agentflow/20261215-155230-fb.md` — 起動しないワークフローの設定テーブル（`workflows.todo_detail_runner` など）まで必須になっている。frontmatter が無い旧形式

## 後片付け

[skill-tools-telemetry](../../skill-tools-telemetry/00-overview.md) が本プランを `depends_on` で参照していて未完了なので、プランフォルダの削除は保留する。
