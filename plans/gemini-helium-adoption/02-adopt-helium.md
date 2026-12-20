---
type: Plan Step
status: implementing-done
---

# Step 2: SSOT と参照を helium に替える

## やること

- `registry/models.yaml` の daily に `gemini-helium` を足し、`gemini-4-hydrogen` を外す。
- `gemini-3.8-flash` から agy の surface を外し、採用理由を書き直す。
- agentflow の見本のエイリアスを `agy-hydrogen` から `agy-helium` に替える。見本の effort は `medium` にする（Step 1 で `low` は条件を満たさなかった）。

### `models.yaml` に書く内容

| 対象                | 変更                                                                                                                                                                                                                                                                                                    |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `gemini-helium`     | `roles: [daily]`。`evaluated` は評価日・55・1.5・7.5・両軸の Pareto。surface は `openrouter`（カタログ）・`google-api`（モデルページ）・`agy`（Step 1 の実行）。`note` に coding agent の指数が hydrogen より 2 低いことと、実行で比べた結果                                                            |
| `gemini-4-hydrogen` | `models` から外す                                                                                                                                                                                                                                                                                       |
| `gemini-3.8-flash`  | agy の surface と、`note` の agy の記述を消す。`exception` は「Google API を直接使う場所での最安」に直す                                                                                                                                                                                                |
| `gemini-4-neon`     | agy の `how` を「`agy models` の一覧で確認、未実行」に直す。`verified_at` は付けない                                                                                                                                                                                                                    |
| `allow`             | 日付付きの記録に残る `gemini-4-hydrogen` を、`agentflow/AGENTS.md` と `dogfood/model-comparison.md` の `ids` に足す。`config.example.toml` の `gemini-4-hydrogen-low` は `gemini-helium-low` に替える。`agentflow/AGENTS.md` には `gemini-helium-low` を足し、記録に残る `gemini-4-hydrogen-low` も残す |

## 読むべきファイル・実行推奨Grep

**参照の漏れを防ぐため（優先度: 高）**

- Grep: `gemini-4-hydrogen|agy-hydrogen|gemini-3\.8-flash`（全サブモジュール。`output/` は除く）
- 読む: `registry/models.yaml` — 冒頭の書き方、`models`、`allow`

**見本とテストの結び付きを確認するため（優先度: 高）**

- 読む: `workflow/agentflow/config.example.toml` — agy の例、`limits.agy`、`options.agy.effort` のコメント
- 読む: `workflow/agentflow/src/agentflow/common/test_config.py` の `test_additional_core_example_resolves_in_all_workflows` — 見本のエイリアス名を直接使う

## 触るファイル

- 変更: `registry/models.yaml` — 上の表
- 変更: `maintenance/docs/model-selection.md` — 「例外」の `gemini-3.8-flash` の説明と、下の「ルール更新ポイント」
- 変更: `workflow/agentflow/config.example.toml` — エイリアス・ID・確認日・effort の例。軽い作業の案内から flash を外し、helium の effort `low` は勧めない。「機械的な書き換えなら `low` から試す」は hydrogen での実測なので、そう分かるように書く
- 変更: `workflow/agentflow/src/agentflow/common/test_config.py` — エイリアス名
- 変更: `workflow/agentflow/AGENTS.md` — agy の節に helium の確認記録を足し、effort の衝突の例を helium に替える。実行例のコマンドは `agy-helium` に替え、12-04 の確認は当時の `agy-hydrogen` で行ったと書く

## 決定事項・注意点／落とし穴

- **日付付きの記録にある hydrogen は書き換えない**。当時動かしたモデルの事実なので、helium の記録を別に足す。
- **見本のエイリアス名と `test_config.py` は同じコミットで替える**。片方だけだとテストが落ちる。
- **effort 付きの ID は `allow` に書く**。検査は ID の完全一致で見るので、`gemini-helium` を登録しても `gemini-helium-low` は未登録の警告になる。
- `test_agy_core.py` の hydrogen はダミーのデータなので替えない。
- `limits.agy` の上限は変えない。Step 1 で測った 1 反復の最大は 14 ステップ・150,125 トークンで、今の値（50・500,000）に収まる。
- 見本では effort を明示する。helium の既定は `high` で、書かないと使用量が増える。
- **`reviewed_at` はこのステップでは更新しない**。ファイル全体の見直しは Step 3 で終わる。
- 指数の写しは実装時に取り直す。プランの値は 2026-12-20 のもの。

## ルール更新ポイント

`maintenance/docs/model-selection.md` に書く。

- 「例外」: `gemini-3.8-flash` を残す理由。
- 「新しいモデル・ツールを足すとき」と「更新手順」: 提供が続いていて禁止する理由の無いモデルは、`retired` に入れず `models` から外すだけでよい。残る記録は `allow` に書く。
- 「手元で確かめる ID」: agy は `agy models` で一覧を見られる。今は「一覧のコマンドが無いもの」に入っている。

`agy-cli-docs` スキルには、`agy models` をそのまま実行すると止まるとある。1.6.1 では、出力をパイプに渡して正常に終わった。端末に直接出す場合は確かめていないので、このプランでは直さない。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: `workflow` の変更（サブモジュールで 1 コミット）と、SSOT・文書・ポインタの更新（アンブレラで 1 コミット）の 2 項目。
- **検証**: agentflow のテスト、`just models-check`（終了コード 0 で、hydrogen と helium の未登録の警告が無い）、`just models-refresh-report`（daily の入れ替え候補が消える）。

## 計画との差分

- Step 1 の結果（2026-12-20）を反映した。採用する effort は `medium` だけ。比較の記録（`model-comparison.md`）は Step 1 で書いたので、このステップから外した。
- 見本の `options.agy` は `minimal_agent` だけにあったので、ほかのコンポーネントの `limits.agy` の下にも `medium` の例を足した（書かないと既定の `high` になるため）。
