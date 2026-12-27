---
type: Plan Step
---

# Step 5: 実行中のプランを移す

## やること

`agent-hook-kit` を `agent-compat/plans/` へ、`auto-refactor-improvements` を `workflow/plans/` へ移す。`auto-refactor-found-bugs` は、01 → `workflow`、02 と 03 → `tools`、04 → `mcps`、05 → `skills` に分割する。Step 4 で実行中だったために残したプランがあれば、それも移す。

## 読むべきファイル・実行推奨Grep

**区切りに来ているかを確かめるため（優先度: 高）**

- 実行: `just plans` と `git status --short plans` — `in-progress` のステップが無く、未コミットの編集も無いこと
- 読む: `plans/agent-hook-kit/00-overview.md` — 残りのステップ。`07-dogfood-external` などアンブレラや他リポジトリの作業が残る場合も、中心は `agent-compat`

## 触るファイル

- 移動: `plans/agent-hook-kit/` → `agent-compat/plans/agent-hook-kit/`
- 移動: `plans/auto-refactor-improvements/` → `workflow/plans/auto-refactor-improvements/`
- 分割: `plans/auto-refactor-found-bugs/`
- 変更: 移すプランへの参照元（`auto-refactor-improvements` の `00-overview.md`・`05-measure.md`、`auto_refactor/scope.toml` の `plan` など）

## 決定事項・注意点／落とし穴

| 決定                                                                                | 理由                                                                                                                                    |
| ----------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| 移すのは、ステップの合間か `paused` のときだけ                                      | 実行中のセッションが、開いているファイルを失うため                                                                                      |
| 移す前に、そのプランを進めているセッションが無いかをユーザーに確かめる              | ロックがまだ無く、機械的には分からないため                                                                                              |
| `auto-refactor-found-bugs` は未着手だが、ここで移す                                 | 実行中の `auto-refactor-improvements` が 2 か所からリンクしており、消すとリンク検査が落ちる。直すには実行中のプランを触ることになるため |
| 分割した `tools` のプランに、「skill-tools 1.0.0 より前に済ませる」という条件を写す | `skill-tools-1-0` と同じリポジトリになるので、要れば `depends_on` で書く                                                                |
| 移す前に完了したプランは、移さずに通常の後片付けで消す                              | 消すだけのものを移す意味が無いため                                                                                                      |

- 着手条件・移し方・注意点は [Step 4](04-move-idle-plans.md#決定事項注意点落とし穴) と同じ。

## ルール更新ポイント

- なし。

## 計画との差分

- `auto-refactor-improvements` は、Step 5 の測定（`trial`）が別のセッションで動いている間に移した（2026-12-27 ユーザー判断）。`trial` の判定は元のチェックアウトの変化を見ないので、結果には影響しない。
- `auto-refactor-found-bugs` は、互いに独立しているので単一ファイルのプラン 5 本にした: `workflow` の `agentflow-connectors.md`、`tools` の `skill-tools-found-bugs.md` と `pyinspect-azspeech-found-bugs.md`、`mcps` の `dynamic-prompt-memo-found-bugs.md`、`skills` の `writing-skill-web-bracket-titles.md`。
- `scope.toml` の `plan` には移したプランの名前が無かったので、変えていない。

## 作業単位

- [x] `agent-hook-kit`
- [x] `auto-refactor-improvements`
- [x] `auto-refactor-found-bugs` のうち `workflow` と `tools` の分
- [x] `auto-refactor-found-bugs` のうち `mcps` と `skills` の分と、元のプランの削除

## 進め方

- **実行主体**: メインエージェント。区切りが来るまで `paused` にして待ってよい。
