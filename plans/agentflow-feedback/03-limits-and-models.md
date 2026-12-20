---
type: Plan Step
status: implementing-done
---

# 03: 設定例の上限と、実測したモデルの記録を直す

## やること

1. `config.example.toml` の上限の例を実測に合わせる。copilot_cli・cline・agy は、`todo_runner` の worker と `todo_detail_runner` の 3 コンポーネントを同じ値にする。

   | コア        | 今の例             | 新しい例                                                                   | 実測の最大（1 反復）                          |
   | ----------- | ------------------ | -------------------------------------------------------------------------- | --------------------------------------------- |
   | copilot_cli | 15 ターン・20 万   | 40 ターン・100 万                                                          | 21 ターン・455,248                            |
   | cline       | 15 回・20 万       | 60 回・100 万                                                              | 38 回・850,592                                |
   | agy         | 30 ステップ・20 万 | 50 ステップ・50 万                                                         | 24 ステップ・213,168（01 の数え方に直した値） |
   | codex       | worker に例が無い  | worker に 120 item・40 万を足し、plan の例（60 item・20 万）も同じ値にする | 21 item・247,320                              |

2. 上限の説明に「合計はキャッシュの読み取りを含み、反復の使用量の大半を占めるので、大きめに取る」と書く。
3. 機械的な書き換えの effort の目安を書く: agy は `low` から、codex は `medium` から。
4. cline の例のモデルを、未確認の `cline-pass/kimi-k3.1-pro` から、動作を確かめた `cline-pass/glm-5.3` に替える。
5. `model-comparison.md` に、5 コア・9 設定の比較を節として足す。
6. `registry/models.yaml` に `cline-pass/glm-5.3` を足し、`gemini-4-hydrogen` の agy の確認日を更新する。

## 読むべきファイル・実行推奨Grep

**書き換える場所と規約を確認するため（優先度: 高）**

- 読む: `workflow/agentflow/config.example.toml` — 冒頭のモデルの例、上限の説明のコメント、ワークフローごとの上限
- 読む: `registry/models.yaml` — 先頭の書き方、`deepseek-v4-flash`（`roles: []` と `exception` の先例）、`allow`
- 読む: `maintenance/docs/model-selection.md` — 「役割の外のモデル」「検査」

**比較の書き方を合わせるため（優先度: 中）**

- 読む: `workflow/agentflow/dogfood/model-comparison.md`・`dogfood/README.md`
- 読む: `tools/skill-tools/fb/tools/agentflow/20261220-125620-fb.md`・`20261220-125601-fb.md` — 転記元の表と実測値

## 触るファイル

- 変更: `workflow/agentflow/config.example.toml`
- 変更: `workflow/agentflow/src/agentflow/common/test_config.py` — 例の agy の上限を全ワークフローで 20 万と固定して検査しているので、例を変えると落ちる
- 変更: `workflow/agentflow/dogfood/model-comparison.md`・`dogfood/README.md`（1 行の説明）
- 変更: `maintenance/docs/model-selection.md`（アンブレラ）
- 変更: `workflow/agentflow/AGENTS.md` — `### cores/cline`・`### cores/agy` の実 API の確認に、2026-12-20 の分を足す
- 変更: `registry/models.yaml`（アンブレラ）

## 決定事項・注意点／落とし穴

- 新しい上限は、ターン・回数・ステップが実測の最大の約 1.6〜2.1 倍、トークンが約 1.2〜2.3 倍。codex の item だけは今の execute の値（実測の約 6 倍）にそろえる。上限は暴走を止めるためのもので、正常な反復を止めないことを優先する。cline のトークンだけ余裕が小さいが、最大の 85 万は編集の失敗を 7 回繰り返した反復の値で、FB も 100 万で停止 0 件だった。
- cursor・copilot の例は変えない。実測が無いので「実 API での使用量は未測定」と書く。
- `minimal_agent` の上限は変えない。1 回の問い合わせで、FB の対象外。そのため `test_config.py` の期待値はワークフローごとに分ける。
- `split` に codex の例は足さない。今も無く、実測も無い。
- 例は新しい上限の根拠（日付と実測の最大）をコメントに 1 行で残す。次に見直すときに比べられる。
- codex の effort の目安は `gpt-6-luna` の結果で、例の `terra` では測っていない。`config.example.toml` には「別のモデルでの実測」とだけ書き、ID は `model-comparison.md` を案内する（ID を書くと `models-check` の未登録の警告が増える）。
- `glm-5.3` の例には `role` を書かない。planner に見せる区分で、役割の下限を満たすか分からないため。`note` は「機械的な書き換え」にする。
- `models.yaml` の `glm-5.3`:
  - `openrouter: z-ai/glm-5.3`（2026-12-20 にカタログにあることを確認）、`roles: []`、`exception` に実測と `model-comparison.md` への参照。`deepseek-v4-flash` と違って役割のモデル（kimi）より良いと確かめたわけではないので、「cline で動作と成果を確かめた選択肢」と書く。
  - cline の surface に `verified_at: 2026-12-20`。`how` には、todo_runner 2 実行・`@cline/agents` 0.2.0 と、SDK が解決後のモデル名を返さないので確かめたのは指定した ID までであることを書く。
  - 既存の `kimi-k3.1-pro`（daily）は残す。
- `gemini-4-hydrogen` の agy は `verified_at` を 2026-12-20 にし、`how` に Linux での todo_runner（effort low・medium）を足す。
- `model-comparison.md` に退役 ID（`claude-haiku-4.5`・`gpt-5.6-luna`）を書くと `models-check` がエラーにする。`models.yaml` の `allow` に、このファイルと ID（未登録の `gpt-6-luna`・`cline-pass/minimax-m3.1-flash` も）を足す。**`allow` を先に書く**。後にすると `workflow` のコミットが pre-commit で止まる。
- `config.example.toml` から `kimi-k3.1-pro` を消しても、`allow` の `minimax-m3.1-flash` は残る（ブリッジの確認の記述が引き続き使う）。
- 比較の節に書く読み方の注意: 各設定 1 回ずつなので傾向として読む。`gpt-5.6-luna` の stagnant は当時の不具合でモデルの評価ではない。`--fix-final-verify` は付けていない。今ある Claude と Codex の比較とは課題が違うので、数値を並べない。
- `model-comparison.md` の見出しを 2 つの比較に合う形に直す。「`runs show` の合計ではなく `result.json` の `usage` を分けて数える」も、02 の内訳を見る書き方に直す。
- `AGENTS.md` の `### cores/cline` にある「ID は `config.example.toml` の例と同じ」は、今の例（kimi）とも食い違っている。例への言及を消す。
- 実測に使った別リポジトリの名前・パスは書かない（公開リポジトリのため）。「別リポジトリの TypeScript / Vue」とする。
- 各自の `config.toml` は変わらない。agy を使っている設定は 01 で実質的に厳しくなるので、`AGENTS.md` の「モデルの選び方」にある手で写す案内に、上限も足す。

### 実行中に判明した変更

- `test_config.py` の例の検査に copilot_cli・cline も足した。コメントを外す範囲は空行で区切られるので、例の `[providers.cline-pass]` の後に空行を入れた。
- codex は、例のコメントを外すだけでは設定エラーになる（以前から。`minimal_agent` と、`allowed_models` に入れた場合の `split` に `limits.codex` の例が無い）。例は足さず、必要なコンポーネントをコメントに書いた。確認はその 2 つに上限を補って行った。

### 完了の確認

- 例のコメントを外した写しを一時フォルダに作り、`--help` が設定エラーにならない（API は呼ばない）。copilot_cli・cline・agy・codex の 4 コアで確かめる。
- `just models-check` が終了コード 0。新しい警告が無い。
- `uv run pytest workflow/agentflow/src` が通る。

## ルール更新ポイント

- `registry/models.yaml` がモデルの正。`config.example.toml` と `model-comparison.md` には、役割の判断を重ねて書かない。
- `maintenance/docs/model-selection.md` の「役割の外のモデル」に、上の `glm-5.3` の載せ方を 1 行足す。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「設定例」「比較の文書」「models.yaml」の 3 項目。コミットは `workflow` に 1 つ、アンブレラの `models.yaml` は 04 のポインタの更新と一緒にする。
