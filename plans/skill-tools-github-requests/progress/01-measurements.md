---
type: Plan Progress
---

# Step 1 の後の測定（2026-12-26）

トークン無しの Mac から、skill-tools 0.31.6 を `fdshg693/AI@6609e2d` に対して 1 回ずつ実行した。API の回数は `rate_limit` の `core.used` の差。

| コマンド                      | API の回数（見込み） | 秒   | Step 1 の前の秒 |
| ----------------------------- | -------------------- | ---- | --------------- |
| `skills install task-tracker` | 11（11）             | 16.7 | 69              |
| `templates install plans`     | 11（11）             | 11.3 | 83              |
| `hooks list`                  | 11（11）             | 4.1  | -               |
| `index build`（190 件）       | 11                   | 15.9 | 約 90（175 件） |

- `index build` の時間は、190 件すべての埋め込みの生成を含む。
- どのコマンドも終了コード 0 で、書庫から blob API への切り替えの警告は出なかった。
- 同じ commit の clone を local source にして導入し、`diff -r` で比べた。`skills install`（7 ファイル）・`templates install`（29 ファイル）とも、違いは manifest と `skill-tools.templates.lock` の source の記録だけ。
