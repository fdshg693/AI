# Step 4: `mac` での確認の記録

実施日: 2026-12-20（日本時間）。Claude Code 2.1.353、codex-cli 0.179.0、macOS（arm64）。`just env-install`（`settings.json`）と `just codex-install` で入れた設定のまま動かした。

## 到達

| 確認                                                         | 結果                                                                                      |
| ------------------------------------------------------------ | ----------------------------------------------------------------------------------------- |
| `just verify-client`                                         | その実行のセッション ID で S3 を引き、32 イベント                                         |
| 10 分以上あけて `claude -p` 5 回                             | 各 27〜28 イベント。`event.sequence` に欠けが無く、毎回同じ 4 イベントで終わる            |
| 同じく `codex exec` 5 回（Claude Code と同時に開始）         | 各 22 イベントで、種類と件数が 5 回とも同じ                                               |
| 受け口（CloudWatch）                                         | エラー・スロットルとも 0。間隔をあけた直後の最大応答は 1.33 秒、続けて送ると約 0.3 秒     |
| Codex の出力の本文（`max_bytes = 0`）                        | 計算しないと出ない文字列を `echo` させ、`codex.tool_result` に載らないことを 6 回とも確認 |
| `device-setup.yaml` の新しい期待値（ファイルは変えずに照合） | `ai-logs-claude`・`ai-logs-codex` とも `ok`（443・`http/json`・`json`）                   |

欠けが無かったので、`CLAUDE_CODE_OTEL_SHUTDOWN_TIMEOUT_MS` は足していない。

## まだ確かめていないこと

- VS Code 拡張のログ（ウィンドウの開き直しが要る）
- Codex の対話セッション（`codex exec` だけを試した）
- 1 日使ったときの種類と件数
