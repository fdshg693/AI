---
type: Plan
status: implementing-started
order: 1/2
blocks:
  - ../classify-rollup-cleanup.md # Step 1 の比較と差分の取り込みが終わったら着手可
---

## 実装ステータス

- [ ] [Step 1: 検査で helium の ID を拾えるようにし、agy で実行して確かめる](01-check-and-verify.md)
- [ ] [Step 2: SSOT と参照を helium に替える](02-adopt-helium.md)
- [ ] [Step 3: 下がった指数に合わせて役割の下限を見直す](03-recalibrate-floors.md)

# Gemini Helium の採用とモデル選定の見直し

## 要件

- `google/gemini-helium` が、`google/gemini-4-hydrogen` と同じ単価で上の性能として出た。Google の daily モデルを helium に替え、関連するモデル選択と参照を更新する。
- 見直しで見つかった、選定の前提が崩れている箇所も直す。

### 調べて分かったこと（2026-12-20）

OpenRouter の Models API の値。単価は 100 万トークンあたりの USD。

| モデル              | 入力 / 出力 | intelligence | coding agent | engineering |
| ------------------- | ----------- | -----------: | -----------: | ----------: |
| `gemini-helium`     | 1.5 / 7.5   |           55 |           50 |          59 |
| `gemini-4-hydrogen` | 1.5 / 7.5   |           50 |           52 |          55 |
| `gemini-4-neon`     | 3.0 / 15    |           59 |           59 |          63 |

- **単価は同じで、総合の指数は 5 高い。ただし coding agent の指数は helium が 2 低い**。このリポジトリの Gemini の主な使い先は agentflow の agy コア（コーディング）なので、実行して確かめてから替える。
- `just models-refresh-report` も helium を daily の入れ替え候補に挙げた（入力単価軸・出力単価軸とも最安）。
- agy 1.6.1 の `agy models` に `gemini-helium-{low,medium,high,xhigh}` がある。全プランで使え、effort の既定は `high`（hydrogen は `medium`）。Gemini API のモデルコードは `gemini-helium`。
- **`gemini-3.8-flash` は agy の一覧に無い**。公式の表でも Enterprise だけ。SSOT の「agy での最安」という採用理由が成り立たない。
- **`just models-check` は `gemini-helium` を拾わない**。パターンが `gemini-` の後ろと `author/model` に数字を求めているため、未登録も退役も検出できない。
- **採用モデルの intelligence が、12-17 の写しからほぼ一律に 3〜4 下がった**。モデルの劣化ではなく指数の算出の改定と推測する（改定の告知は見つけていない）。現行の下限のままだと `claude-opus-5-5`・`kimi-k3.1-pro`・`claude-haiku-5-5` が割れる。

参照: [OpenRouter Models API](https://openrouter.ai/api/v1/models)、[Antigravity のモデル一覧](https://antigravity.google/docs/models)、[Gemini API の Gemini Helium](https://ai.google.dev/gemini-api/docs/models/gemini-helium)

## 実装ステップ

| ステップ                           | 内容                                                     | 前提              |
| ---------------------------------- | -------------------------------------------------------- | ----------------- |
| [Step 1](01-check-and-verify.md)   | 検査のパターンを直し、agy で helium と hydrogen を比べる | なし              |
| [Step 2](02-adopt-helium.md)       | `models.yaml`・agentflow の見本・文書を helium に替える  | Step 1 の実行結果 |
| [Step 3](03-recalibrate-floors.md) | 役割の下限と `evaluated` を今の指数に合わせる            | Step 2            |

Step 1 で helium を採用しないと決まったら、Step 2 は止め、Step 3 だけを進める（指数の変化は helium と関係なく直す必要がある）。

Step 2 は Step 3 を待たない。helium（55）は daily の下限を、今の 45 でも変更後の 42 でも満たす。

## 主要な決定事項

| 決定                                                             | 理由                                                                                                                                               |
| ---------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| 比較の題材は、実在の不具合を含む `classify_rollup` の修正にする  | 仕様と変えてはいけない動作が決まっていて同じ基準で採点でき、選んだ差分をそのまま使える。不具合の洗い出しは採点の正解が無いので、動作確認だけに使う |
| Google の daily を hydrogen から helium に替える                 | 選定基準（下限を満たす Pareto 上の最安）どおり。coding agent の指数だけは逆なので、Step 1 の実行で hydrogen に劣らないことを条件にする             |
| hydrogen は `models` から外すが、`retired` には入れない          | 提供は続いていて、coding agent の指数では上。エラーにする理由が無い。残る日付付きの記録は `allow` に書く                                           |
| agy の軽い作業にも helium を effort `low` で使う                 | flash は個人プランの agy で選べない。hydrogen は `low` で足りた。helium は Step 1 で `low` が通ることを条件にする                                  |
| 役割の下限を 32 / 42 / 56 に下げる（ユーザーの決定）             | 指数の目盛りが動いた分だけを直す。根拠は Step 3                                                                                                    |
| `gemini-3.8-flash` は Google API 用として残す                    | aim2 の見本と apify-docs の要約スクリプトが使っている。agy の surface と採用理由だけを直す                                                         |
| complex の `gemini-4-neon` は替えない                            | 指数が 59 で、helium（55）は complex の下限に届かない                                                                                              |
| `models.default`（sonnet）と OpenRouter のツールの既定は替えない | sonnet は Claude Code のログインで使う別枠。aim などの既定は helium よりずっと安いモデルで、役割も違う                                             |

## 変更/新規ファイル一覧

- `skills` サブモジュール: `diagnosing-actions` の `actions_report.py` とテスト（Step 1 の比較の題材。[classify-rollup-cleanup.md](../classify-rollup-cleanup.md) のコードの変更）
- アンブレラ: `maintenance/scripts/check/check_model_refs.py`、`maintenance/scripts/tests/test_check_model_refs.py`、`registry/models.yaml`、`maintenance/docs/model-selection.md`
- `workflow` サブモジュール: `agentflow/config.example.toml`、`agentflow/src/agentflow/common/test_config.py`、`agentflow/AGENTS.md`、`agentflow/dogfood/model-comparison.md`、`agentflow/dogfood/findings/`

## ルール更新ポイント

- `maintenance/docs/model-selection.md` — 数字を含まない ID の扱い（Step 1）、例外の一覧（Step 2・3）、`retired` に入れずに外す場合と agy の一覧コマンド（Step 2）、指数が一律に動いたときの下限の見直し方（Step 3）

## 進め方

- **実行主体**: メインエージェント。ステップどうしが前の結果に依存するので委任しない。
- **TODO化**: 1 ステップ 1 項目。`workflow`・`skills` の変更はサブモジュールでコミットしてから、アンブレラのポインタを更新する。
