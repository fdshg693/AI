---
type: Plan Step
status: implementing-done
---

# Step 1: Claude の notify フックの二重投稿を止める

> [00-overview.md](00-overview.md) の続き。

## やること

`PermissionRequest` の `tool_name` が `AskUserQuestion` か `ExitPlanMode` のとき、Claude アダプタは通知を出さない（`PreToolUse` の 1 件に任せる）。テスト・生成物・ルールを合わせ、この Mac に配置済みのフックを更新して実機で確かめる。

### 原因（FB の調査結果）

AskUserQuestion 1 回で `PreToolUse` と `PermissionRequest`（matcher なし）の両方が発火する。どちらも `async` で、通知の identifier は同じ `session_id`。ヘルパーの `post` は「同じ ID を消してから出す」ので、2 プロセスが同時に走ると、1 件目の取り消しが 2 件目にも及んで両方とも表示されない。usernoted のログで、投稿が 1 件だけの Stop は表示され、質問では取り消されていることを確認済み。フックのログは両方 `ok: true` になるので、ログだけでは失敗に気づけない。

現行の `adapters/claude/notify.py` と `hook.yaml` も同じ分岐・登録であることは、プラン作成時に確認した。修正で直ることは未検証。ExitPlanMode の二重発火も未確認。

## 読むべきファイル・実行推奨Grep

**直す分岐とテストの形を確かめるため（優先度: 高）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/claude/notify.py` の `build_notification()`・`handle()` — `None` を返すと `{"action": "none"}` になり、投稿も削除もしない
- 読む: `agent-compat/hooks/agent-tooling/tests/test_notify_adapters.py` の `test_claude_posts`・`test_claude_ignores_other_events`
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/scenarios/notify/hook.yaml` — Claude と Codex の登録

**競合の仕組みと、Codex の扱いを確かめるため（優先度: 中）**

- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/notify/macos_helper/main.swift` の `post`
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/adapters/codex/notify.py` の `build_notification()`
- 読む: `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md` の「notify」節

## 触るファイル

### 変更（`agent-compat/hooks/agent-tooling/` の下）

- `agent_tooling/adapters/claude/notify.py` — 上の 2 ツールの `PermissionRequest` で `None` を返す。先頭の docstring の `PermissionRequest` の行にも除外を書く
- `tests/test_notify_adapters.py` — 2 ツールの `PermissionRequest` で投稿しないケースを足す
- `agent_tooling/hooks/AGENTS.md`・`agent_tooling/notify/AGENTS.md` — ルール更新ポイントのとおり
- `agent_tooling/hooks/generated/` — `just --justfile agent-compat/hooks/agent-tooling/justfile generate` で作り直す（手編集しない）
- `agent_tooling/adapters/codex/notify.py` とそのテスト — Codex でも二重発火すると確認できたときだけ、`request_user_input` の `PermissionRequest` を同じように除く

### リポジトリの外（実行時にユーザーの承認を取る）

- `~/.claude/hooks/notify.py` と `~/.claude/settings.json` — `skill-tools hooks update notify --global --agent claude`

## 決定事項・注意点／落とし穴

| 決定                                                                                | 理由                                                                                                                            |
| ----------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| 除くのは `AskUserQuestion` と `ExitPlanMode` だけ。`PermissionRequest` の登録は残す | ほかのツールの「許可待ち」はこのイベントでしか出せない。除く 2 つは `PreToolUse` の matcher と同じ集合に保つ                    |
| ヘルパーや identifier の作りは変えない                                              | 「セッションごとに最新の 1 件」「応答したら消す」が identifier ＝ `session_id` に依存している。今回の原因は呼び出し側の二重投稿 |
| Codex は実機で確かめてから直す                                                      | 質問で両方のイベントが発火するかが未確認。確認できない環境なら直さず、未確認と完了記録に書く                                    |

- 別のイベント同士がほぼ同時に投稿すれば、同じ競合は理屈のうえで残る（例: 並列のツール呼び出しの許可待ち）。今回は報告されていないので対象外。見つかったらヘルパー側の排他を別に検討する
- 配置済みの `~/.claude/hooks/notify.py` は今のカタログより古い。更新すると、Copilot から起動されたときに何もしない判定など、今回以外の差分も入る
- 更新の前に `--dry-run` を流す。この Mac のグローバルのフックは skill-tools が直接管理していて、`~/C/settings-multi-host` への書き戻しは要らない（同リポジトリの `docs/macos.md`「スキル・フック」）。配置先を手で直すと drift で更新が止まるので、直すのはカタログの側だけ
- Codex のフックも直したときは `--agent claude,codex` で更新し、Codex の `/hooks` で信頼し直す
- source はローカル clone の作業ツリーなので、コミット前でも更新して確かめられる

### 検証

1. `just --justfile agent-compat/hooks/agent-tooling/justfile test` と `generate-check` が通る
2. 更新後の Claude Code で AskUserQuestion を出す → 「❓ 質問」が 1 件表示され、回答すると消える
3. ExitPlanMode を出す → 「📋 プラン承認待ち」が 1 件表示され、承認すると消える。却下したときに残るかも見る（消すのは `PostToolUse`・`UserPromptSubmit`・`SessionEnd` だけ）。残っても今回は直さず、完了記録に書く
4. 許可が要る Bash を出す → 「🔐 許可待ち」が表示される
5. 表示されないときは `/usr/bin/log show` の usernoted のログで、"Presenting" まで進んだか、取り消されたかを見る
6. Codex で `request_user_input` の質問を出し、通知が表示されるかを見る。Codex アダプタはログを書かないので、表示されなければ 5 と同じログで、同じ ID の投稿が 2 件あるかを確かめる
7. コミット後、元の FB を `skill-tools feedback resolve <path> --as fixed --fixed-in <agent-compat のコミット>` で対応済みにする。FB は今の場所（`fb/tools/skill-tools/`）のままにし、`fb/hooks/` へ移さない

## ルール更新ポイント

- `agent-compat/hooks/agent-tooling/agent_tooling/hooks/AGENTS.md`「notify」節の Claude の行: `PermissionRequest` は `AskUserQuestion`・`ExitPlanMode` を除くこと、理由（`PreToolUse` と同時に発火し、同じ identifier の投稿が macOS で取り消し合う）を足す。Codex を直したらその行も同じように直す
- `agent-compat/hooks/agent-tooling/agent_tooling/notify/AGENTS.md`（macOS の通知の説明）: 同じ identifier をほぼ同時に投稿すると両方とも表示されないことがあるので、呼び出し側は 1 つの操作で 1 件だけ投稿する

## 進め方

- **実行主体**: メインエージェント。通知が見えたかの確認はユーザーに頼む。
- **TODO化**: (1) アダプタ・テスト・生成物・ルール、(2) 配置の更新・実機確認、(3) コミット・アンブレラのポインタ更新・FB の対応済み化、の 3 項目。実機で直ると確かめてからコミットする。

## 実行結果

agent-compat の `8f47707` で修正した。計画との差分なし。`test`（566 passed、2 skipped）と `generate-check` は成功。

- 確認済み（macOS の実機、2026-12-19）: AskUserQuestion の「❓ 質問」と ExitPlanMode の「📋 プラン承認待ち」が 1 件ずつ表示され、応答すると消える
- 「🔐 許可待ち」は、Bash の `PermissionRequest` のペイロードを配置済みのフックへ直接渡して表示を確認した。本物の許可ダイアログからは出していない（許可を省くモードで作業したため。登録は変えていない）
- 未確認: ExitPlanMode を却下したときに通知が残るか
- 未確認: Codex の `request_user_input` で二重発火するか。Codex アダプタは変えていない
