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

## 2. model-refresh の手動実行（2026-12-17）

- PR #15 のマージで `model-refresh.yml` が main に入ったので、`gh workflow run model-refresh.yml --ref main` で 1 回動かした（[run 50040951066](https://github.com/fdshg693/AI/actions/runs/50040951066)）。
- 結果: success。`Write the report` の出力は `needs_issue=False (0 reasons)` で、`Open or update the issue` は skipped（想定どおり issue は立たない）。
- レポート本文はファイル経由でジョブのサマリーに書かれログには出ないので、同じコマンドを手元で動かして中身を確かめた。「Needs a re-evaluation: Nothing」。参考扱いの節に `daily` の出力単価最安 `minimax/minimax-m4`（不採用）と、パレート前線の新顔 5 件（`anthropic/claude-fable-5.2` ほか）が出た。いずれも issue の条件ではない。

## 3. pwdo の実測（2026-12-17、WSL）

- 環境: WSL 側に `@playwright/cli` 0.1.26 を `pnpm add -g` で入れ、`pwdo`/`pwq` はリポジトリの `dist/cli.js` を `node` で直接起動（`PWDO_PWQ` で pwq を指定）。テストサイトは `serve.sh`（nginx）。
- `pwq` は `ask` で応答が返ることを確認（in 1403 / out 93 tok）。
- v4.1-1214 で S1〜S4・short・long を各 3 回、v4-0731（一時的な gitignore 済み `models.json` で alias を追加し、終了後に削除）と `kimi` で S3・S4・long を各 3 回、計 36 走行・約 $0.19。
- 結果は v4.1 が S3 1/3・S4 0/3・long 0/3（ほかは 3/3）、v4-0731 が S3 3/3・S4 2/3・long 2/3、`kimi` が各 2/3（7 倍高い）。表と生の値は `docs/topics/browser-automation/delegation.md`「既定モデルの再実測（2026-12-17）」、要約は `tools/browser/pwdo/README.md`。
- ユーザーの判断で既定を v4-0731 に戻した。`registry/models.yaml` に `deepseek-v4-flash`（`roles: []`・`exception`・`openrouter`）を追加し、不要になった `allow`（pwdo README、delegation.md の v4-0731）を外した。`just models-check` 0 件、`just models-refresh-report` は「Nothing」。

## 計画との差分

- 3 経路の比較は `pwdo` 経路だけ取り直した（自分でやる・サブエージェントは `pwdo` のモデルに依存しない）。
- 既定を変えない前提だったが、実測の結果で v4-0731 に戻し、SSOT に用途限定の例外を足した。

## 完了記録

Step 7 は完了。Step 1〜8 がすべて `implementing-done` になり、プラン全体が完了した。差分は上の「計画との差分」と各ステップの「実行中に判明した変更」のとおり。
