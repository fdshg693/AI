---
type: Rough Plan
status: drafting
---

# GitHub Copilot 対応の後続候補 ラフプラン

[agent-compat-copilot](../../agent-compat-copilot/00-overview.md)（フック `agent_sessions`・`notify` と `agent-logs` の Copilot 対応）で範囲外にした・後回しにした候補。どれも独立していて、着手順は未定。

## 1. Copilot から読まれる Claude 用フックの扱い

- Copilot CLI（と VS Code の Copilot ハーネス）は、リポジトリの `.claude/settings.json`・`.claude/settings.local.json` の `hooks` も読む（`copilot-hooks` スキルの `references/hooks.md`）。
- いまのアンブレラの書き方（`command: "python"` + `args`）では Copilot が `args` を捨てる。同じ書き方が `site/`・`skills/`・`tools/`・`workflow/` の `.claude/settings.json` にもある。

### 現状（Copilot CLI 1.0.120・Windows で実測）

- Copilot は引数なしの `python` を pwsh 経由で起動し、stdin のペイロード（JSON）を **Python のコードとして評価する**。スクリプトは走らない。
- ペイロードに `true`・`false`・`null` が無ければ dict リテラルとして評価され、何もせず exit 0。アンブレラの実セッション（`~/.copilot/logs/process-1796390254767-9056.log`）では pwsh が 13 回起動し、エラーは 1 回だけ。
- エラーになるのは `stop_hook_active: false` を含む `Stop`（agentStop）。`NameError: name 'false' is not defined` で exit 1、ログに `[ERROR] Hook from "repo settings" execution failed` が残る。手元で同じペイロードを `python` に流しても再現した。
- 安全面の害は無い（リテラルの評価だけで、ペイロード中の文字列がコードとして実行されることはない）。
- コストは起動時間: pwsh と python の起動で 1 回約 0.7 秒（上のログで pwsh 起動からエラーまで 0.68 秒）。`PostToolUse`（matcher `*`）は Copilot のツール呼び出しのたびに発火する。このあいだエージェントが待たされるかは未確認。
- `CwdChanged`・`UserPromptExpansion` は Copilot に無いイベントだが、`hooks` フィールド全体が捨てられることはない（ほかのフックは走っている）。

### 将来の害（Copilot が `args` を通すようになったら）

- `long_run_collector` が Copilot のツール呼び出しを数え、`decision: "block"` で注意を促すメッセージを Copilot に送り込むおそれがある。PascalCase のイベント名で読まれた場合のペイロードは Claude 互換なので、そのまま「動いてしまう」。
- `long_run_statement_collector` は Claude 用の transcript 形式を前提に Copilot の `transcriptPath` を読む。失敗しても止まらない作りなので、たぶん空振りで終わる。
- `stop_alert`・`agent_sessions`（Claude アダプタ版。Copilot 用のアダプタとは別）も Copilot で走る。

### 直し方

- Claude 用フックだけを Copilot から外す設定は無い（リポジトリ設定の `disableAllHooks` は Copilot 用を含む全ソースを止める）。そのため、Copilot が何かしら起動するコストは消せない。
- 案 A（推奨）: Claude アダプタのスクリプトは `build.py` が生成している（`agent_tooling/adapters/claude/*.py` の先頭に AUTO-GENERATED の印）。生成テンプレートの入口に「`COPILOT_CLI=1`（Copilot がフックに渡す）なら何もせず 0 で終わる」を 1 か所足せば、全フック・全サブモジュールに届く。ただし今はスクリプト自体が起動しないので、この判定は一度も実行されない。将来への保険で、今のログのエラーは消えない。
- 案 B: `command` を文字列形式（`python <パス>`）にし、案 A の判定を今から効かせる。Stop のエラーは消えるが、毎回スクリプトまで読み込むので起動は今より重くなる。採らない。
- 案 C: 何もしない（Copilot の更新ごとに `args` を通すようになったかを確かめる）。
- 方針: 案 A だけを入れ、今のログのエラーは許容する。

## 2. agent-logs: VS Code の旧チャット（`chatSessions`）

- [05-agent-logs-adapter.md](../../agent-compat-copilot/05-agent-logs-adapter.md) の「VS Code の旧チャット」に読み方の下調べがある（差分ログの再生、`workspace.json` との対応、`Code`・`Code - Insiders` だけを見る）。
- 新しい VS Code は `session-state` に書くので、古い会話を探したいときだけ要る。需要が出てから着手でよい。
- 迷っている点: `session-state` と同じ会話が二重に出ないか（移行の有無は `copilot-logs` スキルでも未確認）。

## 3. 実機で確かめていない点

- VS Code の Copilot ハーネスで `notification` イベントが発火するか（`copilot-hooks` の未確認事項）。発火しないなら VS Code では `notify` が `agentStop` だけになる。macOS の実機が要る。
- `.claude/rules` の `paths:` は Copilot CLI で確かめた（本文は載らず一覧だけ、モデルが必要に応じて読む）。VS Code の Copilot ハーネスで同じかは未確認。`scoped_rules` の Copilot 版を作る必要が出るのは「一覧だけでは読まれない」ことが実務で問題になったときだけ。

## 次にやること

1. 1 の案 A を詳細プランにする（`build.py` の生成テンプレートのどこに判定を入れるか、`.claude` に登録される全スクリプトに入れてよいか）。
2. 2・3 は需要か実機が揃ったら詳細プランにする。
