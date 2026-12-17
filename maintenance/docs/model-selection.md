---
type: Design Decision
title: モデル選定の SSOT（registry/models.yaml）
description: Explains how this repository decides which AI model to use for which role (simple / daily / complex intelligence floors, cheapest model on the input-price Pareto front from `openrouter-models compare`, the same core as openrouter-site), how registry/models.yaml records the adopted models, the ID each core or tool takes (Claude Code aliases vs full API IDs, Copilot's dotted names, ClinePass, Cursor, agy, OpenRouter), which IDs are unverified, retired IDs and their successors, and the paths exempt from the check. Use before writing or changing a model ID anywhere in the repository (config examples, GitHub Actions, agentflow settings, skill text), when choosing a model for a new tool or workflow, when a model-reference check fires, or when re-evaluating the models.
tags: [repo-wide]
generated: { by: reference_agent/claude-opus-5-5, at: 2026-12-17T00:00:00Z }
status: draft
---

# モデル選定の SSOT（registry/models.yaml）

リポジトリ内で使う AI モデルは、[`registry/models.yaml`](../../registry/models.yaml) を正とする。設定サンプル・GitHub Actions・agentflow の設定・スキル本文にモデル ID を書くときは、先にここを見て、役割に合ったモデルの、そのコア／ツール向けの ID（`surfaces`）を使う。

この SSOT は生成の入力ではなく**検査の入力**（[repo-ssot-pattern](./repo-ssot-pattern.md) の `local-configs.yaml` と同じ扱い）。モデル ID は TOML・JSON・YAML・Markdown に散らばっていて、書式ごとに生成器を持つと保守が重い。代わりに、追跡ファイルに出てくる ID を SSOT と突き合わせて、退役 ID や未登録 ID を見つける（`just models-check`。検査の節は Step3 で足す）。

## 選定基準

### コスパの物差し

コスパは openrouter-site と同じ手段で測る。`openrouter-models compare --json`（[tools/openrouter](../../tools/openrouter/README.md) の core）が出す、worst-case の per-M 単価と Artificial Analysis の intelligence index の Pareto フロンティアをそのまま使い、独自の算出ロジックは書かない。

- **入力単価軸を主にする**（`compare` の既定 `--price prompt`）。コーディングエージェントはキャッシュ読みを含めて入力トークンが圧倒的に多く、Claude Code の実測では費用の約 3/4 が入力側だった（出力 1 トークンあたり入力約 15 トークン相当）
- 同点に近いときは出力単価軸（`--price completion`）と、ブレンド単価の目安 `15 × 入力 + 出力` で比べる
- サブスクリプション課金のコア（Claude Code ログイン・Codex ログイン・Copilot・ClinePass・Cursor）も OpenRouter の単価を共通の物差しにする。実費は契約形態で変わるので、その差は各モデルの `note` に書く

### 役割

| 役割      | intelligence 下限 | 用途                                                                   |
| --------- | ----------------- | ---------------------------------------------------------------------- |
| `simple`  | 35                | 要約・分類・定型の書き換え（aim などの単発テキスト処理）               |
| `daily`   | 45                | 通常のコード修正。agentflow の `models.default`、todo_runner の worker |
| `complex` | 58                | 計画・タスク分割・設計・難しいデバッグ                                 |

役割ごとに「下限を満たす Pareto 上の最安」を採る。下限さえ決めれば最安は機械的に決まり、定期的な見直しでも同じ手順で再判定できる。long-context は候補がほぼ 1M 級になったので独立の役割にせず、`daily` に含める。

### 例外

下限を満たさないモデルを採るとき、または OpenRouter の物差しで測れないモデルを採るときは、そのモデルに `exception` を理由付きで書く（検査がこれを見て誤検知しない）。現在の例外は次のとおり。

- `gemini-3.8-flash` — simple の下限未満。Google のモデルを選ぶ場面（agy）での最安として採る
- `gpt-6.2-sol` — complex の下限未満。Codex・Cursor の complex の基本。`gpt-6.3-astra` は単価が 4 倍なので、まれに使う高額枠として別に持つ
- `composer-2.5`・`grok-4.7-medium` — Cursor の自社モデルで、別料金枠かつ OpenRouter に無いので下限を当てはめない。Cursor の Gemini 系は不具合報告があるので採らない

## SSOT の書き方

| キー                                  | 中身                                                                                                                                                                                 |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `reviewed_at`・`review_interval_days` | ファイル全体を最後に見直した日と、見直しの間隔。期限を過ぎると検査が警告する                                                                                                         |
| `roles`                               | 役割ごとの `min_intelligence` と用途                                                                                                                                                 |
| `models`                              | 採用モデル。`roles`・`openrouter`（OpenRouter の ID）・`evaluated`（評価日・intelligence・入出力単価・どの軸の Pareto に載ったか）・`exception`・`surfaces`・`note`                  |
| `models[].surfaces`                   | コア／ツールごとの指定 ID。`verified_at` は実 CLI・実 API で ID を確かめた日、`how` は確かめ方（または未確認の理由）。`verified_at` が無いものは**未確認**で、確かめるまで推奨しない |
| `retired`                             | 使ってはいけない ID（`fnmatch` パターン、ID 全体に当てる）と後継・理由。検査でエラーにする                                                                                           |
| `allow`                               | 検査から外すパス（アンブレラ相対の `PurePosixPath.full_match` グロブ）と ID の組。テストのダミー ID・日付付きの検証記録など。理由必須                                                |

`evaluated` の単価・intelligence は「なぜ選んだか」を diff に残すための評価時点の写しで、見直しのたびに上書きする。正確な現在値は openrouter-site か `openrouter-models compare` を見る。

`surfaces` の `core` は agentflow のコア名（`claude`・`codex`・`copilot`・`cursor`・`cline`・`agy`）に加え、API に直接渡す場所の `anthropic-api` と、OpenRouter 経由のツール（aim / aim2 / pwq / pwdo）の `openrouter` を使う。

### エイリアスとフル ID

- **Claude Code**（agentflow の claude コア、`claude --model`）はエイリアス `haiku`・`sonnet`・`opus`・`fable` を使う。CLI が最新に解決するので陳腐化しにくい。解決後の実 ID は agentflow のログ（`result.json` の `model`）で確かめる
- **API に直接渡す場所**（GitHub Actions・Agent SDK の設定など）はフル ID（`claude-sonnet-5-5` 等、`anthropic-api` の surface）を使う
- **Copilot** はドット区切り（`claude-sonnet-5.5`）、**Cursor** は effort の接尾辞付きのハイフン区切り（`claude-opus-5-5-high`）、**ClinePass** は `cline-pass/` 接頭辞と、同じモデルでも表記がコアごとに違う。別のコアの表記を流用せず、そのコアの surface を写す

## 新しいモデル・ツールを足すとき

1. 役割を決め、`openrouter-models compare --json`（必要なら `--price completion`・`--domains engineering`）で下限を満たす最安を探す
2. 使うコア／ツールで実際に指定できる ID を確かめ、`surfaces` に `verified_at` と `how` を付けて足す。確かめられないなら `verified_at` を付けずに理由を `how` に書く
3. 置き換えた古い ID は `retired` に後継付きで足す
4. `just models-check` で、リポジトリ内に残る古い参照を洗い出して直す

## 関連

- [repo-ssot-pattern](./repo-ssot-pattern.md) — SSOT の置き方。この SSOT は生成ではなく検査の入力
- [aim-automation](./aim-automation.md) — 単発テキスト処理でのモデルの段の選び方（simple の主な使い先）
- [repo-layout](./repo-layout.md) — `registry/` をサブモジュールから `_umbrella/registry` の Junction で参照する
