---
type: Plan Progress
---

# Step 2 の後の測定（2026-12-26）

トークン無しの Mac から、skill-tools 0.31.9 を `fdshg693/AI@6609e2d` に対して、上から順に続けて実行した。毎回新しい空のプロジェクトを使った。API の回数は `rate_limit` の `core.used` の差。

| コマンド                      | API の回数（見込み） | 秒   | Step 1 の後の秒 |
| ----------------------------- | -------------------- | ---- | --------------- |
| `skills install task-tracker` | 7（7）               | 13.0 | 16.7            |
| `templates install plans`     | 8（8）               | 10.1 | 11.3            |
| `skills install task-tracker` | 7（7）               | 8.7  | -               |
| `templates install plans`     | 8（8）               | 10.2 | -               |
| `skills install task-tracker` | 7（7）               | 9.9  | -               |
| `hooks list`                  | 3（3）               | 2.1  | 4.1             |
| `index build`（190 件）       | 8                    | 15.3 | 15.9            |

- 合計 48 回で、上限の 60 回に収まった。どれも終了コード 0 で、blob API への切り替えの警告は出なかった。
- `index build` の直後だけ `rate_limit` が 0 を返した。8 回は、実行前の 40 と、もう一度見たときの 48 の差。
- 同じ commit の clone を local source にして導入し、`diff -r` で比べた。`skills install`（7 ファイル）・`templates install`（29 ファイル）とも、違いは manifest と `skill-tools.templates.lock` の source の記録だけ。
