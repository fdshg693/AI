---
type: Plan Step
status: implementing-in-progress
---

# Step 7: SSOT を定期的に最新化する仕組み

## やること

`maintenance/scripts/check/model_refresh_report.py` で `openrouter-models compare --json` を取り直し、SSOT の採用モデルと比べた差分（役割の下限を満たす Pareto 上の最安が変わった・採用モデルが Pareto から落ちた・単価や intelligence が変わった・新モデルが出た）を Markdown で出す。GitHub Actions（`.github/workflows/model-refresh.yml`）で月 1 回実行し、差分があれば issue を立てる（既存の open issue があれば更新）。SSOT の更新そのものは人またはエージェントが手順に沿って行い、`reviewed_at` を更新する。

## 読むべきファイル

- 優先: `tools/openrouter/README.md`（compare の JSON 出力・レート制限の注意）、`registry/models.yaml`
- Actions の慣習: `.github/workflows/openrouter-site.yml`（openrouter の CLI をビルドして使う手順）、`maintenance/docs/gh-actions-lifecycle.md`、既存の issue を立てる workflow（`*-issue-triage.yml` の権限）
- ローカル実行の慣習: `maintenance/scripts/justfile`、`maintenance/docs/justfile-conventions.md`

## 触るファイル

- 新規 `maintenance/scripts/check/model_refresh_report.py`・同テスト（compare の JSON を fixture にして差分判定を試す）
- 変更 `maintenance/scripts/justfile` — `models-refresh-report`
- 新規 `.github/workflows/model-refresh.yml` — `schedule`（月 1）＋`workflow_dispatch`、`issues: write`
- 変更 `maintenance/docs/model-selection.md` — 更新手順（レポートを見る → Step1 と同じ基準で再判定 → `models.yaml` 更新 → `just models-check` → 検出された参照を直す）

## 決定事項・注意点／落とし穴

- OpenRouter の Models API は認証不要なので、Actions にシークレットは要らない。リクエストは月 1 回の数件に留める。
- Actions は SSOT を自動で書き換えない（採用は判断を伴う。PR の自動作成もしない）。issue に差分と更新手順へのリンクを書くだけ。
- Pareto の差分はノイズ（小さな値動き）が多い。issue を立てる条件は「採用モデルの入れ替え候補がある」「採用モデルが API から消えた」「`reviewed_at` の期限切れ」に絞り、単価・intelligence の小さな変動はレポート本文にだけ載せる。
- OpenRouter の compare に載らない ID（ClinePass・Copilot の名前・cursor・agy）と Claude エイリアスの解決先は、Actions では確かめない（ログイン・キーが要る）。レポートは SSOT の `surfaces.*.verified_at` の期限切れを列挙するだけにし、issue 本文に「手元で確かめる手順」（`agentflow minimal_agent --model <alias>` の `result.json` の `model` を見る、各 CLI のモデル一覧コマンド）へのリンクを書く。
- Anthropic の新世代が OpenRouter に載ったこと（`anthropic/claude-*` の新 ID）は compare で分かるので、それを「エイリアス解決先が変わった可能性」として issue に出す。
- Actions の追加は `maintenance/docs/gh-actions-lifecycle.md` の手順に従う。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`: 定期更新の節（誰が・いつ・何を見て・どこを直すか）

## 進め方

- **実行主体**: メイン単独。
- **TODO化**: 「レポートスクリプト＋テスト＋just」「Actions と docs」の 2 コミット。Actions は `workflow_dispatch` で 1 回手動実行して確認する。

## 実行中に判明した変更

- 2026-12-17: スクリプト・テスト・just・Actions・docs を実装しコミットした。`compare` は Pareto 上のモデルしか返さないので、存在確認には `openrouter-models list --json --limit 1000`（カタログ全件、472 件）を足した（リクエストは計 3 件）。Pareto 外の採用モデルの単価の変化は追えず、レポートにも出ないことを `model-selection.md` に書いた
- 出力単価軸の最安が採用モデルでない場合（現状 daily の `minimax/minimax-m4`）は issue の条件にせず本文だけに出す。入力単価軸を主にする選定基準に合わせた
- **残り**: `workflow_dispatch` による手動実行は main にマージした後でないとできない。マージ後に 1 回動かし、サマリーにレポートが出ること（issue は立たない想定）を確かめてから、このステップと概要を `implementing-done` にして完了記録を書く
