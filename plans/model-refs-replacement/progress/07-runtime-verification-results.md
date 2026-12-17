# Step 7 実行メモ（実機確認）

## 1. Claude Code のエイリアスの解決先（2026-12-17、WSL・サブスクリプションのログイン）

`agentflow minimal_agent "OKとだけ答えて" --model <alias> --config ~/.config/agentflow/config.toml --log-dir <scratch>` を 1 回ずつ実行し、`agent.jsonl` の `model` を見た。

| エイリアス | 解決先              | cost_usd |
| ---------- | ------------------- | -------- |
| `haiku`    | `claude-haiku-5-5`  | 0.0007   |
| `sonnet`   | `claude-sonnet-5-5` | 0.0134   |
| `opus`     | `claude-opus-5-5`   | 0.0268   |

3 件とも `registry/models.yaml` の `name` と一致したので、`claude` surface に `verified_at: 2026-12-17` と解決先を書いた。

### sonnet の 1M コンテキスト

- 計画との差分: `minimal_agent` はプロンプトを argv で渡すので、Linux の 1 引数の上限（128KB）を超える入力を渡せない。同じ Claude Code のエイリアスを `claude -p --model sonnet --output-format json --tools ""` に標準入力で渡して確かめた。
- 入力: `Record NNNNN: code <5 桁> <ギリシャ文字 6 語>.` を 16,000 行（約 979KB）並べ、末尾近くの Record 15801 の code を問うた。
- 結果: 正答（22807）。`usage.cache_creation_input_tokens` 463,943、`modelUsage.claude-sonnet-5-5.contextWindow` 1,000,000。200K を超えて成功したので確認済みとした。
- 費用: `total_cost_usd` 2.09（sonnet 1.86 + Claude Code が内部で呼んだ haiku 0.23）。事前の見積もり約 $0.5 は、1 文字あたりのトークン数を少なく見積もり、1 時間キャッシュの書き込みの割増を数えていなかった。次に取り直すなら、行数を半分（約 230K トークン）にすれば十分。

## 2・3. 保留

- model-refresh: `git ls-tree origin/main .github/workflows/model-refresh.yml` が空（`wsl` が main より 32 コミット先行）。
- pwdo の実測: `OPENROUTER_API_KEY` が環境に無く、`command -v pwdo` が `/mnt/c/...` を指す。
