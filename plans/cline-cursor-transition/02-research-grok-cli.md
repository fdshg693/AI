---
type: Plan Step
---

# Step 2: `grok` の実機調査

> [00-overview.md](00-overview.md) の続き。結果の要約はこのファイルに、生の出力は `progress/02-grok-cli.md` に書く。

## やること

`grok` をこの端末に入れ、使い捨てのプロジェクトで動かして、Step 3 の判断に要る事実を集める。コードは書かない。

## 調査観点

上から順に行う。**1 で使えないと分かったら、2 以降のうち課金やログインが要るものは飛ばし**、Step 3 に進む。

1. **契約**: 旧 Cursor プランのアカウントで `grok` にログインし、モデルを使えるか。使えるなら、どの枠から引かれるか。
   - 公式文書は「組織のチームは先にプランを統合する」とだけ書き、個人の旧プランには触れていない
2. **旧 CLI への影響**: `grok` を入れても `agent`・`cursor-agent` が残り、版が変わらないか。旧 CLI が自動で `grok` に切り替わるか。
   - `~/.cursor/grok-switch-background.json` に `attempts: 0`、`lastProcessSkipReason: "headless"` とある。対話で起動すると切り替わるおそれがある
   - 対話で起動するのは `interactive-cli-wrapper` と `ai-usage`（Windows だけ）
3. **フックの二重の実行**: `.claude/settings.json` と `.cursor/hooks.json` の両方に記録用のフックを置き、`grok -p` と対話のそれぞれで、どれが何回動くかを見る。
   - 渡される環境変数（`CURSOR_VERSION`・`CLAUDECODE`・`GROK_*`）と、stdin のキー
   - Claude Code 用の成果物の先頭にある判定（`CURSOR_VERSION` があれば何もしない）が、`grok` で働くか
   - `~/.claude/settings.json`（端末全体のフック）も読むか
   - Claude Code の Bash から `grok` を起動したとき（`CLAUDECODE` が引き継がれる）と、`grok` のシェルから Claude Code を起動したとき（`GROK_HOOK_*` が漏れるか）
4. **フックの契約**: 拒否・文脈の追加・`Stop` の続行に、どの応答の形が効くか。信頼していないときに `-p` で何が起きるか。
   - 公式文書では、止める力の無いイベントの stdout は無視される。`PostToolUse` で文脈を足す `nested_agents_md`・`scoped_rules` は、`grok` では働かない見込み。働かないなら、Step 3 の D の範囲が小さくなる
   - 時間切れの既定は一律 5 秒ではない（`Stop`・`PostToolUse`・`SubagentStop` は 600 秒、`UserPromptSubmit` は 30 秒、`SessionEnd` は 1.5 秒、残りは 5 秒）
   - 時間切れ・異常終了・壊れた応答では、止めずに進む。止めたいフックには `failClosed` が要る
5. **指示の読み込み**: `grok inspect --json` をこのリポジトリで動かし、`AGENTS.md` と、それを取り込む `CLAUDE.md` が二重に読まれないか、スキルがどこから見つかるかを見る。
6. **記録**: `~/.grok/sessions/<cwd>/<id>/updates.jsonl` と `summary.json` の形。発言・ツールの入力と結果・使用量・サブエージェントが取れるか。
   - 手がかり: `ccusage-docs` スキルの写しの「Grok Build CLI Data Source」
7. **ヘッドレスの出力**: `grok -p --output-format json|streaming-json` のイベント、使用量、費用、終了コード（成功・`--max-turns` 超過・認証エラー・中断）。`--tools`・`--sandbox`・`--deny` で、読み取り専用と保護ファイルを表せるか。
8. **Agents Window の記録**: 今の `agent-logs` の Cursor アダプタで、最近のセッションが読めるか。

## 決定事項・注意点／落とし穴

| 決定                                                                                | 理由                                                               |
| ----------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| 公式のインストールスクリプトで足す。`cursor-agent update --channel grok` は使わない | 後者は旧 CLI を置き換える。旧 CLI は知識スキルとモデルの確認に要る |
| スクリプトは先に取得して読み、それから実行する                                      | PATH・既存のコマンド・設定に何をするかを確かめるため               |
| `GROK_HOME` を一時フォルダに向け、`--no-auto-update` を付ける                       | 端末の設定を汚さず、調査中に版が変わらないように                   |

- **始める前にユーザーの了承を得る**: `grok` を入れること、ログインすること（ブラウザでの操作が要る）、枠を少し使うこと。アカウントの統合の画面が出ても進めない。元に戻せない。
- 入れる前に `agent --version` と、`~/.local/bin` の `agent`・`cursor-agent` のリンク先を控える。変わったら、控えたリンク先に戻す（`cursor-agent update --channel cursor` は、`agent` から更新した場合の戻し方で、ここでは当てはまらない）。`grok` の消し方は、スクリプトを読んだときに、置かれるファイルから控える。
- `GROK_HOME` を変えても、`~/.claude/` と `~/.cursor/` は読まれうる。端末全体のフックが動いても困らない、使い捨てのプロジェクトで行う。
- 記録用のフックは、値を伏せて環境変数の**名前**だけを書き出す。キーを progress に残さない。
- 結果には `grok --version` と日付を必ず添える。

## 調査結果

（実行時に書く。観点の番号ごとに 1〜3 行と、Step 3 のどの判断に効くか）

## 作業単位

- [ ] 導入と、契約・旧 CLI への影響（観点 1・2）
- [ ] フックと指示の読み込み（観点 3〜5）
- [ ] 記録と出力（観点 6〜8）

## 進め方

- **実行主体**: メインエージェント。ログインだけユーザーが行う。
