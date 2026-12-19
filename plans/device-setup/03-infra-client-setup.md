---
type: Plan Step
status: implementing-done
---

# Step 3: infra の端末側の手順をそろえる

## やること

一覧から指す手順を、`mac`・Windows・WSL のどれでもそのまま実行できる状態にする。

1. **ai-logs**: `just env-install` を、実行した OS に合わせて動くようにする。macOS・Linux（WSL の中を含む）では、その端末の `~/.claude/settings.json` に入れる。`settings.json` を同期する端末向けに、管理者設定の `managed-settings.d/ai-logs.json` へ入れる指定も足す（既定は今の `~/.claude/settings.json`）。
   - Codex の `~/.codex/config.toml` の `[otel]` も同じコマンド群で入れ、消せるようにする（`just codex-install`／`codex-purge`）。TLS の受け口に届くかは Step 5 で確かめる。
2. **agent-log-archive**: README の「初回」を、基盤を作る手順（全体で 1 回）と端末ごとの手順に分ける。2 台目以降は Terraform を使わず、接続文字列を受け取って `.env` に入れ、1 回アップロードしてから定期実行を登録する。
3. **各 infra の README** に「端末側の設定」節を置き、要る・要らないを書く。

## 読むべきファイル・実行推奨Grep

**ai-logs の送信設定を変えるため（優先度: 高）**

- 読む: `infra/ai-logs/scripts/client_env.py` — 対象の選び方、バックアップ、値を出さない規則
- 読む: `infra/ai-logs/docs/client-setup.md`、`infra/ai-logs/justfile` の `env-*`・`verify-client`

**端末ごとの手順を分けるため（優先度: 中）**

- 読む: `infra/agent-log-archive/README.md` の「初回」「毎日」、`schedule/job.example.yaml`
- 読む: `workflow/automation/README.md` — OS ごとの登録と、`sync` が YAML に無いジョブを消す動き
- 読む: `infra/agent-mailbox/README.md` の「端末」、`tools/agent-mailbox/README.md` の「セットアップ」

## 触るファイル

### 変更

- `infra/ai-logs/scripts/client_env.py`・`infra/ai-logs/justfile` — 実行した端末を対象にする指定を足し、既定を OS で決める
- `infra/ai-logs/scripts/verify_client.sh` — `mktemp --suffix` と素の `python` が macOS で動かないので直す
- `infra/ai-logs/docs/client-setup.md`・`infra/ai-logs/README.md` — macOS の手順、管理者設定に置く手順、Codex の手順（必須になったので「今は使っていない」の記述を直す）
- `infra/agent-log-archive/README.md` — 手順の分割
- `infra/agent-mailbox/README.md`・`infra/azure-speech/README.md`・`infra/skill-tools-telemetry/README.md` — 「端末側の設定」節
- `infra/AGENTS.md` — 節を置く規則

## 決定事項・注意点／落とし穴

| 決定                                                                              | 理由                                                   |
| --------------------------------------------------------------------------------- | ------------------------------------------------------ |
| Windows での既定（Windows と WSL の両方）は変えない                               | 今の手順と使い方を壊さない                             |
| 2 台目以降の端末に Terraform の状態を持ち込まない                                 | 状態には秘密が平文で入る。端末に要るのは接続文字列だけ |
| 管理者設定は `settings.json` を同期する端末だけで使い、置き場所は引数で明示させる | 端末ごとの同期の有無はこのリポジトリからは分からない   |
| 秘密は利用者が自分の端末で写す                                                    | AI の会話とログに残さない                              |

注意点:

- レシピは素の `python` を呼ぶが、`mac` の `bash -c` では見つからない（alias だけ）。`uv run` に替える。
- 今の `windows` の指定は、実際には「実行したユーザーのホーム」に書く。名前と動作をそろえ、書き込む前に対象がすべて使えるかを確かめて、途中まで書いて失敗する状態を無くす。
- `settings.json` の書き込みは直接の上書きで、実行中の Claude Code と競合しうる。一時ファイルからの置き換えにし、読んだ後に変わっていたら中止する。新規作成時の権限は 600 にする。
- `mac` では `make env` も `~/.claude/settings.json` の `env` を書く。`make env` は自分が入れたキーだけを消すので共存できるが、同じ `OTEL_*` を両方で定義しない。
- 管理者設定の場所は macOS が `/Library/Application Support/ClaudeCode/`、Linux・WSL が `/etc/claude-code/`、Windows が `C:\Program Files\ClaudeCode\`。書くには管理者権限が要る。WSL は Windows 側のファイルを既定で読まないので、WSL の中にも置く。
- 管理者設定が JSON として壊れていると Claude Code が起動しない。一時ファイルに書いて検証してから置き換える。
- 管理者設定は、Claude Code を使うユーザーが読めないと黙って無視される。トークンを含むので、そのユーザーだけが読める権限にする。
- 管理者設定は `--settings` より優先される。`verify-client` と `env-emit` の一時的な上書きは効かないので、その端末では設定済みの値で確かめる形にし、文書にも書く。
- 置き場所を移すときは、管理者設定に入れてから `~/.claude/settings.json` の 5 キーを消す。
- Codex の `config.toml` には Codex 自身が書く項目（`[hooks.state]`・`[projects]` など）がある。`[otel]` 以外の内容とコメントを変えない。`endpoint` は `/v1/logs` まで書く。既に別の `[otel]` があれば上書きせずに止める。
- 書き込みのバックアップ `settings.json.ai-logs.bak` にはトークンが残りうる。権限を元のファイルと同じに保つ。
- 定期実行の `sync` は、渡した YAML に無いジョブを登録解除する。端末に既存の `timer.yaml` があれば、1 ジョブを書き足す手順にする。
- `mac` の定期実行は GUI ログイン中だけ動く。doctor の許容日数は、数日使わない端末でも騒がない長さにする。

## 実行中に判明した変更

- Step 1 の結果で、管理者設定への書き込みと、必須になった Codex の `[otel]` の自動化・送信確認を足した（「やること」「決定事項」「注意点」「進め方」）。

- Step 2 で `registry/device-setup.yaml` ができた。`ai-logs-codex` の `fix`・`doc` は今の README を指しているので、コマンドと手順を作ったら直す（`ai-logs-claude`・`agent-log-archive` の `doc` も、分けた節の見出しに合わせる）。

- 実装時の変更（詳細は [progress/03-implementation-notes.md](progress/03-implementation-notes.md)）:
  - 管理者設定への書き込みは `just env-install managed`。実行した OS にだけ入り、書けたら `~/.claude/settings.json` の 5 キーを自動で消す。
  - Codex の `[otel]` は実行した OS にだけ入る（Windows から WSL の中へは入れない）。
  - `verify-client` は、VM への SSH 鍵が無い端末では Claude Code 自身の送信結果だけで判定する。
  - 実環境への送信、macOS・Windows での管理者設定、Windows での動作は未確認。Step 5 に移した。

## ルール更新ポイント

- `infra/AGENTS.md` — 「各基盤の README に『端末側の設定』節を置く（要らないならそう書く）。変えたらアンブレラの `registry/device-setup.yaml` も直す」

## 進め方

- **実行主体**: メインのエージェントか、`infra/` を担当するサブエージェント 1 つ。
- **TODO化**: 「ai-logs の macOS・Linux 対応と管理者設定」「Codex の `[otel]`」「agent-log-archive の手順の分割」「各 README の節」の 4 つ（`infra/` の中）。
- 確認: 一時的なホームを使い、既存キーが残ること・2 回実行しても同じ結果になること・値が出力に出ないことを見る。実機の `~/.claude/settings.json` への書き込みと送信の確認は、Step 5 でユーザーの了承を得て行う。
