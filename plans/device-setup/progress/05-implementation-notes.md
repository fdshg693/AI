# Step 5 実装メモ

> [../05-handoff.md](../05-handoff.md) の詳細。実施日は 2026-12-19。

## 確かめたこと（`mac`）

| 対象              | 方法                                                                      | 結果                                                                                   |
| ----------------- | ------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| doctor            | `doctor.profile: owner` を付けて `skill-tools doctor --exit-code`         | 必須の不足 5 件から 0 件。終了コード 0                                                 |
| doctor の検出     | 設定を複製した一時的なホームで、`OTEL_EXPORTER_OTLP_HEADERS` を消して戻す | `missing` になり、戻すと `ok`                                                          |
| ai-logs（送信）   | `just verify-client`                                                      | 成功（SSH 鍵が無いので Claude Code 自身の送信結果で判定）                              |
| ai-logs（到達）   | 鍵のある端末の Grafana で本人が見る                                       | 本人から「全部終わった」と報告。エージェントは見ていない                               |
| agent-log-archive | `just daily` の後、LaunchAgent を `launchctl kickstart` で 1 回動かす     | どちらも成功。2,492 セッションを取り込み、`just search` で `mac` の会話が見つかった    |
| agent-mailbox     | `agent-mailbox inbox`                                                     | 成功（届いている依頼は無し）                                                           |
| Codex のフック    | doctor の `codex-hook-trust`                                              | 信頼の記録あり。Codex で依頼が実際に表示されるかは、agent-mailbox の Step 6 で確かめる |

## 計画との差分

- **Codex の更新**: mise で入れた Codex の自己更新は、pnpm で入れたものと誤判定して失敗する。`mise upgrade npm:@openai/codex` で 0.166.0 から 0.179.0 に上げた。
- **`doctor.profile`** は端末のファイルにだけ書いた。正本（settings-multi-host）に無いので、次の同期で消えうる。依頼文の 2 で正本に足す。
- **依頼文**は公開文書に置くので、端末名を除いた一般形にした。端末ごとの事情は渡すときに添える。

## 完了記録

- **範囲**: Step 1〜5。`mac` は必須の不足 0 件。依頼文と端末ごとの補足をユーザーに渡した。
- **未確認**: Windows・WSL の実機での doctor、管理者設定での送信、Windows での `just env-install`。依頼を受けた側が最初の 1 台で確かめる。
- **差分**: 上の「計画との差分」のとおり。
- **後片付け**: つながっていた agent-mailbox のプランは 2026-12-20 に削除済み。このフォルダの削除を保留する理由は無い。
