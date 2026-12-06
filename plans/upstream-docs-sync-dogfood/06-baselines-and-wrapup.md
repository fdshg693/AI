---
type: Plan Step
status: implementing-done
---

# Step6: 残り 12 対象の baseline 作成と締めくくり

## やること

- state の無い 12 対象（`antigravity-docs`・`agy-cli`・`cline-docs`・`cline-cli`・`codex-docs`・`copilot-cli`・`cursor-docs`・`cursor-cli`・`github-copilot-docs`・`kilo-docs`・`kilo-cli`・`ai-chat-apps`）を 1 つずつ回し、初回の state を作る。
  - 初回は `Baseline created` で差分が出ないので、手順 4〜7 は無い。スキルの更新もしない。
  - この Mac に CLI が無い対象（`agy`・`cline`・`cursor agent`・`kilo` など）は `FAILED` になるのが正常。失敗として報告され、前回値（無い）を壊さないことだけ確かめる。
- 全体を通して分かったことを `upstream-docs-sync/README.md` に戻す（対象ごとの所要時間、失敗しやすい対象、モデル割り当ての最終結果）。
  - Step5 claude-cli の回で、haiku の編集役が周りの括弧（全角・半角）に合わせなかった。手順 6 の指示に「周りの表記に合わせる」を足すか決める（[progress/05-live-run.md](progress/05-live-run.md)）。
  - Step5 claude-code の回で、差分と無関係な既存の誤りが更新対象に混ざった（Sonnet の読み直しで旧版と比べて分かった）。手順 5 の区分に「差分と無関係な既存の誤り（ユーザーに直すか確認する）」を足すか決める。
  - Step5 codex-cli の回で、差分が無くても生成物の `fetched_at:` だけが書き換わって `skills/` に残った。手順 2 の「差分が無ければ報告して終える」に、時刻だけの変更を戻すことを足すか決める。
- 台帳 `maintenance/skill-risk/dogfood.yaml` に `upstream-docs-sync` の判定を `record_dogfood.py`（`maintenance/plugin/skills/skill-dogfooding/scripts/`）で書く。`maintenance/plugin/` のスキルは `--fb` が使えないので、要点は `note` に書く。
- 完了記録を書き、概要を `implementing-done` にする。

## 読むべきファイル

- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（対象と前提 CLI）
- `maintenance/docs/skill-risk-maintenance.md`（台帳の書き方）
- `progress/02`〜`05`

## 触るファイル

- `maintenance/plugin/skills/upstream-docs-sync/state/*`（新規。スクリプトが書く）
- `skills/plugins/*/skills/*/output/*`（変更、サブモジュール。取得スクリプトが書き換える生成物）
- `maintenance/plugin/skills/upstream-docs-sync/README.md`（変更）
- `maintenance/skill-risk/dogfood.yaml`（変更。`record_dogfood.py` で書く。手編集しない）
- `plans/upstream-docs-sync-dogfood/progress/06-wrapup.md`（新規。完了記録）

## 決定事項

- baseline 作成は対象を分けて回すが、コミットは docs 系・CLI 系でまとめてよい（スキルの更新を伴わず、出どころを追う必要が薄いため）。
- `antigravity-docs`・`codex-docs` は出力が gitignore されているので、`skills/` のコミットには出てこない。

## ルール更新ポイント

- `upstream-docs-sync/README.md`: ドッグフードで分かった落とし穴（対象ごとの所要時間、失敗しやすい対象、モデル割り当ての見直し結果）。

## 進め方

- **実行主体**: メイン。
- **TODO化**: baseline 作成（docs 系・CLI 系の 2 TODO）、README への反映、台帳への記録、完了記録の 5 TODO。

## 実行中に判明した変更

- 出力をコミットしている docs 系 5 対象は、初回でもコミット済みのスナップショットとの差分が出た。ユーザーの判断で要約せず、スナップショットだけをコミットした。詳細は [progress/06-wrapup.md](progress/06-wrapup.md)。
