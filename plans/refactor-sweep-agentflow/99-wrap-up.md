---
type: Plan Step
status: implementing-done
---

# Step 99: 比較のまとめ・スキルへの反映・後片付け

## やること

- 全実行の findings と `progress/` の数値から、Claude（sonnet）と Codex（terra）の比較をまとめ、プランを消しても残る `workflow/agentflow/dogfood/model-comparison.md`（新規）に書く（カテゴリ別の解消率・手直し量・反復数・トークン・失敗の種類、実 ID と `reviewed_at`、リポジトリの難しさの偏りの注記）。
- finding-refactor-targets スキルに「機械的な指摘を agentflow でまとめて直す」流し方を足す。agentflow-dogfood スキル・`task-ideas.md` に、大きいチャンクでの目標文の型と上限を反映する。
- agentflow 自身の改善を `workflow/agentflow/dogfood/backlog.md` に整理する。
- 残った指摘・持ち越しを書き出し、`just analyze` の前後の件数を完了記録に残す。dogfood の worktree・ブランチがすべて cleanup 済みか `dogfood.py list --repo <各リポジトリ>` で確かめる。

## 持ち越し

（各 STEP のトリアージで、後回しにしたものをここに足す）

- Step 3: SIM115 6 件（`workflow/automation` の一時ファイル 2、ロックファイル 4）は誤検知として残した。ロックの 3 つの `output.py` は別パッケージなので Step 5 で共通化しなかった
- Step 3: B023 7 件（`tools/skill-tools/skill_tools/workflows/__init__.py` の `add_skill`）は誤検知として残した。Step 7 ではこの関数を対象にしなかったので残っている
- Step 3: agentflow-dogfood スキルに「複数パッケージを検証するときは `none` + `--verify`」「静的解析の実行は取り込み時に解析用の設定で流し直す」を足すかを決める
- Step 4: `mcps/dynamic_prompt/server/tests/test_quiz_gate.py` の `test_lock_tiers_and_a_second_connection_sees_the_deadline` は、ランダムな scrypt の base64 に `pw` が入ると落ちる不安定なテスト。平文のパスワードを、base64 に現れない文字を含むものに変えて直す
- Step 4: `tools/llm/aim2` の `typecheck` は前から落ちる（`@ai-sdk/provider` の版が 2 つ入り、`src/providers/openrouter.ts` が TS2322）。依存の版をそろえるかを決める
- Step 4: knip collector の `DYNAMIC_EXPORTS`（`tools/llm/aim2/src/providers/*`）は、default export を消したので対象が無くなった。外すなら `test_analysis_collectors_knip.py` も直す
- Step 5: パッケージをまたぐ重複（`web-research` の CLI 間の `output.py`・CLI の共通部分、pwdo と pwq の `config.ts` など）を共通パッケージにまとめるかは、依存を足す判断なのでユーザーに確認する。今は `intentional-copy` に分類
- Step 5: todo_runner と todo_detail_runner の `run()` の引数（重複 4 件）を dataclass にまとめるかは、次に引数を足すときに決める
- Step 5: テストの無いスクリプトは「変更前後の出力を比べるスクリプトを `--verify` に渡す」形を task-ideas.md に足す
- Step 7: 変更前後を比べる検査の作り方を task-ideas.md に足す。(1) base から作った worktree とメインとで差分 0 になるか先に試す、(2) 外部への通信を塞ぐ、(3) 見たい分岐が出力に現れているか数える
- Step 7: `runs.py` の `_state_diffs`（認知的複雑度 24）と `common/loop.py` の `_iterate`（27）は分割していない
- Step 7: cx-show の 3 回の検証の fail と反復 3 は検査の欠陥によるもの。モデルの比較の反復数・費用・失敗からは除く
- 比較では、Codex のトークンの約 9 割がキャッシュの読み取りであることを踏まえ、`result.json` の `usage` からキャッシュを分けて数える

## 読むべきファイル・実行推奨Grep

**まとめの材料（優先度: 高）**

- 読む: `plans/refactor-sweep-agentflow/progress/*.md` と `workflow/agentflow/dogfood/findings/` のこのプランの実行分
- 実行: `just analyze` を流し、開始時（`progress/02-pilot.md` に記録した件数）と比べる

**反映先（優先度: 高）**

- 読む: `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`・`workflow/.claude/skills/agentflow-dogfood/SKILL.md`・`references/task-ideas.md`・`workflow/agentflow/dogfood/backlog.md`

## 触るファイル

### 新規

- `workflow/agentflow/dogfood/model-comparison.md` — Claude と Codex の比較（プラン削除後も残す）

### 変更

- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md` — 流し方の節を足し、`meta.version` 0.1.0 → 0.1.1
- `workflow/.claude/skills/agentflow-dogfood/SKILL.md`・`references/task-ideas.md` — 目標文の型と上限（SKILL.md を変えたら `meta.version` を上げる）
- `workflow/agentflow/dogfood/backlog.md`
- `workflow/agentflow/dogfood/README.md` — `model-comparison.md` を一覧に足す
- `plans/refactor-sweep-agentflow/progress/99-completion.md`（新規。完了記録）

## 決定事項・注意点／落とし穴

| 決定                                                                                  | 理由                                                                       |
| ------------------------------------------------------------------------------------- | -------------------------------------------------------------------------- |
| モデルの比較の結論には、実 ID と `registry/models.yaml` の `reviewed_at` を必ず添える | モデルが変わったあとに読み直せるように（dogfood スキルの findings の約束） |
| finding-refactor-targets には手順の要点とリンクだけを書き、比較の数値は書かない       | スキルは手順の正本。数値は `model-comparison.md` と findings に残す        |

- このプランは完了後に削除する（[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け)）。残すべき結論はスキル・backlog・findings に移してから消す。

## ルール更新ポイント

- `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`: 「agentflow でまとめて直す」節（チャンクの切り方、目標文の型、選定と取り込みはメインのエージェントが行うこと、向いたモデル）
- `workflow/.claude/skills/agentflow-dogfood/references/task-ideas.md`: 「粒度」に大きいチャンクの上限を足す。「エージェントはシェルを使えない」は Codex には当てはまらない（読み取り専用のシェルを持つ）ので書き分ける
- `workflow/.claude/skills/agentflow-dogfood/SKILL.md`: 手順 1 の「$1 以内」を、大きいチャンクでの目安に合わせて直す
- `workflow/agentflow/dogfood/README.md`: `model-comparison.md` への 1 行

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 「比較のまとめ」「スキル 2 つへの反映」「backlog」「完了記録と cleanup の確認」の 4 項目。

## 実行中に判明した変更

- 持ち越しのうち、`test_quiz_gate.py` の不安定なテストと knip collector の `DYNAMIC_EXPORTS` は、この STEP で直した。残りの行き先は [progress/99-completion.md](progress/99-completion.md)。
