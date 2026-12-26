---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [ ] `mcps/memo/.env` に `MEMO_DB_PATH` を書いている端末では、更新後に開く DB が変わる。今までのメモは既定の `src/memo/memo.db` にあるので、要るなら移す（Step 4）
- [ ] `dynamic_prompt` の採点の修正は、Cloud Run へデプロイし直すまで本番に効かない。デプロイするかはユーザーが決める（Step 4）
- [ ] 入れなかった任意の改善: `skill-tools` の `hooks` の dry-run の表示、`content_hash` の改名と、それに付ける `--global` 直後の `status`、除外した source の登録ルートの重なりの各テスト、`pyinspect` の `_decide` が `_Plan` を返す形（プラン作成時）
- [ ] `llms-full.txt` のセクション境界の判定は、3 つのスクリプトで違うまま。実物で差が出たら直す（プラン作成時）

## 完了記録
