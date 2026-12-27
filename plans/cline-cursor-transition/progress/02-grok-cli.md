# Step 2 の生データ: `grok` の調査

## 導入前の状態（2026-12-28）

- `agent --version`: `2026.12.23-045d656`
- `~/.local/bin/agent`・`~/.local/bin/cursor-agent` → `~/.local/share/cursor-agent/versions/2026.12.23-045d656/cursor-agent`
- `grok`・`~/.grok` は無い。`~/.cursor/hooks.json` も無い
- `~/.claude/settings.json` のフック: `notify.py`（8 イベント）と `agent_mailbox.py`（`SessionStart`）
- `~/.cursor/grok-switch-background.json`: `attempts: 0`、`lastProcessSkipReason: "headless"`

## 公式インストールスクリプト

`https://x.ai/cli/unified/install.sh`（取得 2026-12-28、sha256 `5e50eb97…b85fc20`）。実行せずに読んだ。

- `$GROK_HOME/downloads/` に本体（約 300 MiB）、`$GROK_HOME/bin/` に `agent-host`・`grok`・`agent`・`gork` のリンク、`$GROK_HOME/config.toml` に更新元を書く。
- `$HOME/.local/bin/` に `agent-host`・`grok`・`agent`・`gork` のリンクを作る。`grok` と `agent` は、既にあっても置き換える（`gork` は空いているときだけ）。`cursor-agent` は、無いときだけ作る。
- 例外: 旧 CLI の `grok-switch.json` が `pending`・`active` なら、`grok`・`agent`・`config.toml` に触らない。
- `$HOME/.local/bin` が PATH に無いと、シェルの設定ファイル（zsh は `$HOME/.zshrc`）に追記する。
- 版は引数で固定できる。sha256 と `--version` を照合してから置く。
- リンク先は `$HOME`、本体は `$GROK_HOME` で決まるので、両方を一時フォルダに向ければ、端末には何も置かない。消すときは一時フォルダを消す。

## 旧 CLI の自動切り替え（`2553.index.js` を読んだ結果）

次のどれにも当たらないとき、裏で `grok` に切り替える。成否は `~/.cursor/grok-switch-background.json` に残る。

| 飛ばす理由                       | 条件                                                            |
| -------------------------------- | --------------------------------------------------------------- |
| `headless`・`ci`・`proxy`        | `-p` など対話でない起動、CI、プロキシ                           |
| `unsupported_platform`           | Windows など                                                    |
| `opted_out`                      | `~/.cursor/grok-switch-opt-out.json` がある、または切り替え済み |
| `switch_record`                  | `~/.cursor/grok-switch.json` がある                             |
| `attempts_exhausted`・`cooldown` | 3 回試した、または前回から 24 時間以内                          |
| `logged_out`・`gate_closed`      | 未ログイン、サーバー側の許可が閉じている                        |

`grok-switch-opt-out.json` は中身を読まず、あるかどうかだけを見る。

## 公式文書（2026-12-28 取得）

- 旧プランは「そのまま動く」。枠は月ごとの 2 つ（自社モデルと他社モデル）。端末版 `grok` で旧プランが使えるかは、はっきり書いていない（`legacy-cursor-plans.md`）。
- 新 CLI は `grok --version` が `2.` で始まる。組織のチームは、先にプランの統合が要る（`whats-new.md`）。
- `.claude`・`.cursor` の読み取りは、環境変数でも個別に切れる（`GROK_CLAUDE_HOOKS_ENABLED=0`・`GROK_CURSOR_HOOKS_ENABLED=0` など。`settings/reference.md`）。

## 隔離した環境（2026-12-28、`grok 2.0.25 (d45bc0d81417, public 1.0.116) [unified]`）

- `HOME`・`GROK_HOME` を一時フォルダに向けて公式スクリプトを実行した。`GROK_HOME` を変えても `$HOME/.grok/runtime` ができるので、`HOME` も変える必要がある。
- 未ログインの `-p --output-format json`: stdout に `{"type":"error","message":"Not signed in. …"}`、終了コード 1。
- 認証情報は `$GROK_HOME/auth.json`（0600）。消せばログアウトと同じ。

## `grok inspect --json`

- 信頼前: `projectTrusted: false`。フックには `waitsForFolderTrust: true` が付き、プロジェクトの指示は一覧に出ない。
- `--trust` を付けると `trusted_folders.toml` に残り、プロジェクトの `AGENTS.md`・`CLAUDE.md` とフックが出る。
- Cursor 形式のフックのエラー: ``this Cursor hook won't run, because `[features] cursor_hook_entries` is off``
- `async` のエラー: `field 'async' is not supported, so the hook runs without it`

## 同梱の文書（`$GROK_HOME/docs/user-guide/10-hooks.md`・`14-headless-mode.md`）

- 端末全体のフックも、フォルダを信頼するまで動かない。
- フックに渡る変数: `GROK_HOOK_EVENT`・`GROK_HOOK_NAME`・`GROK_SESSION_ID`・`GROK_WORKSPACE_ROOT`・`CLAUDE_PROJECT_DIR`。Cursor 形式にだけ `CURSOR_PROJECT_DIR`・`CURSOR_VERSION` が足される。
- 同じコマンド・引数・`env` のフックは、複数の場所にあっても 1 回だけ動く。
- 終了コード: 0 成功、1 エラー（フックによる停止を含む）、130 SIGINT、143 SIGTERM。
- `json` には `usage`・`modelUsage`・`total_cost_usd`・`total_cost_usd_ticks`・`num_turns`・`stopReason` が入る。費用は、サーバーが全額を返したときだけ出る。
