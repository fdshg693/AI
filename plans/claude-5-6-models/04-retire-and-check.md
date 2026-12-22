---
type: Plan Step
status: implementing-done
---

# Step 4: 5.5 を退役にし、検査を通す

## やること

5.5 の Claude API の ID と OpenRouter の ID を `retired` に入れ、残す記録を `allow` に書き、検査を通してコミットする。

## 読むべきファイル・実行推奨Grep

- **`allow` の書き方（優先度: 高）**: `maintenance/docs/model-selection.md`「検査」、`registry/models.yaml` の既存の `allow`
- **コミット手順（優先度: 高）**: `maintenance/plugin/skills/committing/SKILL.md`

## 触るファイル

- `registry/models.yaml`（変更）— `retired` に 6 件（`claude-opus-5-5`・`claude-sonnet-5-5`・`anthropic/claude-opus-5.5`・`anthropic/claude-sonnet-5.5`・`claude-opus-5-5-high`・`claude-sonnet-5.5`）、`allow` に Step 3 で残した記録（すべて `ids` 付き）
- サブモジュールのポインタ（`workflow`・`skills`）

## 決定事項・注意点／落とし穴

- **退役は参照の置き換えが終わってから足す。** 先に入れると、CI と、その ID を含むファイルのコミットが止まる。
- **Cursor の `claude-opus-5-5-high` と Copilot の `claude-sonnet-5.5` も退役に足す。** Step 1 で 5.6 の ID を確認できた。足す前に、残る参照を確かめる。
- **パターンに `*` を付けない。** 退役にする ID だけを完全一致で書き、記録や例にある別の接尾辞の ID を巻き込まない。
- **既存の `allow` と重なる箇所がある。** `skills/plugins/cc-knowledge/skills/claude-code-debugging/logs-and-settings.md` などには既に項目がある。Step 3 の後に残る 5.5 の参照は、`agent-compat/docs/differences/*.md`・`model-comparison.md`・`log-format.md` の 8 ファイルだけで、`workflow/agentflow/AGENTS.md` への追加は要らない。
- **退役はこのリポジトリでの不採用を表す。** 5.5 は提供が続いていて、5.6 が拒否したときの代替先にもなる。`reason` を「提供終了」と書かない。

検証:

- `just models-check` が警告なし・終了コード 0（2027-01-05 以降は `gemini-4-hydrogen` の agy の確認期限切れが別に出る。本プランの不備ではない）
- `just models-refresh-report` に、Claude の入れ替え候補・新世代の通知が出ない
- 検査スクリプトのテスト（`test_check_model_refs.py`・`test_model_refresh_report.py`）と agentflow のテストが通る

## 実行中に判明した変更

- ポインタは Step 3 のコミットで更新済みなので、このステップではアンブレラだけをコミットした。
- `openrouter-models` が PATH に無く、レポートは `tools/openrouter/dist/cli.js` を指定して実行した。`just` 経由では `--cli` の空白を含む値の引用符が外れて失敗するので、`maintenance/scripts` で `python -m check.model_refresh_report` を直接呼んだ。

検証結果と残件は [progress/99-completion.md](progress/99-completion.md)。

## ルール更新ポイント

- なし

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「退役と検査」「2 段階コミット」の 2 項目。push と PR はユーザーの指示を待つ。
- **残件**: agy（helium）が未確認のまま終わるなら、`how` に理由を残し、完了記録に書く。
