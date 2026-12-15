---
type: Plan
status: implementing-done
---

## 実装ステータス

- [x] 再開セッションの `cost-state` と記録先を知識スキル `claude-logs-investigate` に反映する

# Claude Code の再開セッションに関する FB 対応 実装プラン

## やること

2026-12-14 に `skill-tools --fb` で届いた 2 件（スキル `claude-logs-investigate`、ツール `agent-logs`）に対応する。

1. `log-format.md` に、再開（`claude -p -r`）しても同じ `<sessionId>.jsonl` に追記されること、`cost-state` は再開をまたいで累積し続けることを書く。
2. `log-format.md` に、最後の `cost-state` より後の API 応答の費用は含まれないことを書く。
3. fork 先の `cost-state` は fork 後の分だけで、コピーされた応答（`forkedFrom` 付き）を含まないことを書く。結果 JSON の `total_cost_usd` も累積値であること（FB が誤解した原因）も添える。
4. プロジェクトのフォルダ名がシンボリックリンク解決後の実パスから作られることを、実機で確かめてから書く。

`agent-logs` は変更しない。費用の集計は正しく、`startTime` が同じで値が増える `cost-state` から最後の値を採ることは、既存の `test_sessions_and_dedup`（0.05 → 0.12 で `cost == 0.12`）が固定している。

## 前提: FB の「0 から数え直される」は誤り

両方の FB は「再開のたびに `cost-state` が 0 に戻る」とし、区切って合算する案を出しているが、**合算は実装しない**。FB と金額・時刻が一致するセッション（Claude Code 2.1.322）の記録は次のとおりで、2 回目の値は 1 回目を含んでいる。

| 項目                       | 1 回目の終了時 | 再開後の終了時 | 再開後の応答の usage |
| -------------------------- | -------------- | -------------- | -------------------- |
| `totalCostUSD`             | 0.0075381      | 0.00792324     | -                    |
| `inputTokens`              | 1173           | 1175           | 2                    |
| `outputTokens`             | 48             | 51             | 3                    |
| `cacheReadInputTokens`     | 0              | 36984          | 36984                |
| `cacheCreationInputTokens` | 36984          | 37052          | 68                   |
| `startTime`                | 1797241070668  | 1797241070668  | -                    |

- 再開後の増分は、再開後の応答の usage とすべて一致する。再開分だけの費用は約 0.00039 で、セッションの合計は 0.00792。合算すると 0.01546 になり、1 回目を二重に数える。
- この端末の 308 セッション（`cost-state` があるもの）で、`totalCostUSD` の減少も `startTime` の変化も 0 件。`cost-state` が複数あるのは 3 セッションで、残り 2 つも累積している。

## 読むべきファイル・実行推奨Grep

**書き換える記述を確認するため（優先度: 高）**

- 読む: `skills/plugins/cc-knowledge/skills/claude-logs-investigate/log-format.md` — 「`cost-state`」、末尾の「実データからの推定」「未確認事項」、フォルダ名の説明
- Grep: `cost-state|enc-cwd` — 同スキル内で同じ説明をしている箇所

**agent-logs を変更しない根拠を確認するため（優先度: 低）**

- 読む: `agent-compat/logs/agent-logs/agent_logs/adapters/claude.py` — `_summarize` が最後の `cost-state` を採る箇所と docstring
- 読む: `agent-compat/logs/agent-logs/tests/test_claude.py` — `test_sessions_and_dedup`

**コミット手順を確認するため（優先度: 中）**

- 読む: `maintenance/plugin/skills/committing/SKILL.md`

## 触るファイル

- 変更: `skills/plugins/cc-knowledge/skills/claude-logs-investigate/log-format.md` — 上記 1〜4。未確認事項の「`/resume` や fork のあとで…」は、対話の `/resume` だけを残す
- 変更: `skills/plugins/cc-knowledge/skills/claude-logs-investigate/SKILL.md` — `<project>` の説明にリンク解決を添え、`meta.version` を 1 つ上げる

`agent-compat` サブモジュール（`agent-logs`・`agent-logs-cli` スキル）は変更しない。

## 決定事項・注意点／落とし穴

| 決定                                                    | 理由                                                   |
| ------------------------------------------------------- | ------------------------------------------------------ |
| `agent-logs` の費用は最後の `cost-state` のまま         | 再開をまたいで累積しており、現在の値が正しい           |
| 値が減ったときの合算も先回りして入れない                | 実例が無い。見つかったら、そのときの記録をもとに決める |
| 「費用は過小になる」という注意書きは足さない            | FB の根拠が誤りで、書くと利用者を誤らせる              |
| 確認範囲（2.1.322、Linux/WSL2、`claude -p -r`）を添える | 公式記載のない、版に依存する挙動のため                 |

- 最後の `cost-state` が常に全応答を含むとは限らない。最後の `cost-state` の後に assistant の応答が記録され、その費用が入っていないセッションが 1 件ある。原因（中断など）は未確認なので断定しない。
- シンボリックリンクの挙動は 2.1.322（WSL2）で確認済み。フォルダ名もレコードの `cwd` も実パスになる。
- `claude-code-debugging/logs-and-settings.md` にも `<project>` の説明があるが、形式の正本ではないので変更しない。
- `agent-logs` のトークン合計は fork でコピーされた応答も数えるため、fork 元と重複する。費用は重複しない。今回の FB の範囲外なので別課題とする。
- 実ログの値・セッション ID・パスをスキルに写さない（公開リポジトリ）。
- FB のファイルは gitignore 済みのローカルファイル。消さずに残す。

## 検証

- `log-format.md` の本文・「実データからの推定」・「未確認事項」の 3 か所で、再開と `cost-state` の説明が食い違っていない。
- `skills` のコミット時に pre-commit の検査（`meta.version` の更新を含む）が通る。

## ルール更新ポイント

- 新しいルールファイルは不要。形式の正本は `log-format.md` で、今回の変更がそのまま更新になる。

## 進め方

- **実行主体**: メインエージェント単独。
- **TODO化**: `skills` のコミット、アンブレラのポインタ更新の 2 項目。着手前にプランレビューを 1 回行い、`status` を `ready` にする。

## 計画との差分

- プランレビューと実機確認を受け、fork の `cost-state`、`total_cost_usd` の意味、シンボリックリンクの確認結果を「やること」「触るファイル」「注意点」に反映した。

## 完了記録

- 範囲: `claude-logs-investigate` の `log-format.md` と `SKILL.md`（1.0.6）を更新し、`skills` でコミットした。
- 検証: `claude -p` と `claude -p -r` をリンク側のフォルダで実行し（2.1.322、WSL2）、累積の継続と実パスの使用を確認した。`lint_plans.py` と pre-commit は成功。
- 差分: 「計画との差分」のとおり。`agent-logs` の fork でのトークン重複は未対応。
