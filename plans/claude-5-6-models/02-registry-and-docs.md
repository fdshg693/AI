---
type: Plan Step
status: implementing-done
---

# Step 2: SSOT と選定文書を更新する

## やること

`registry/models.yaml` を Index v5.1 の尺度で再評価し、Claude の 2 モデルを 5.6 に置き換える。選定基準の文書を合わせる。

## 読むべきファイル・実行推奨Grep

- **更新手順（優先度: 高）**: `maintenance/docs/model-selection.md` の「更新手順」「例外」「エイリアスとフル ID」
- **検査が読むキー（優先度: 中）**: `maintenance/scripts/check/check_model_refs.py` の `load_config`、`maintenance/scripts/check/model_refresh_report.py`（`evaluated` に intelligence が無いモデルの扱い）

## 触るファイル

- `registry/models.yaml`（変更）
  - `roles` の下限を 32 / 42 / 55 にし、Index v5.1 の値であることをコメントに書く
  - `claude-sonnet-5-5`・`claude-opus-5-5` の項目を 5.6 に置き換える（`surfaces` は Step 1 の結果。`note` も見直す）
  - `gemini-helium` を足す
  - 残る全モデルの `evaluated` を取り直し、`reviewed_at` を実施日にする
  - 既存の `retired` で `successor` が 5.5 のものを 5.6 に替える
- `maintenance/docs/model-selection.md`（変更）— 下限の表、例外、ID の例、下の「ルール更新ポイント」
- `maintenance/scripts/tests/test_check_model_refs.py`（変更）— 実際の SSOT を読むテストが 5.5 の ID を直書きしているので 5.6 にする

## 決定事項・注意点／落とし穴

- **着手時に数値を取り直す。** 概要の表は 2026-12-22 の写し。Pareto 上の最安が変わっていたら、役割の決定を見直す。
- **`evaluated` の単価は最悪ケースで書く。** Models API の `pricing` には長いプロンプト用の `overrides` が別にあるので、基本単価を写さない（haiku・terra・sol・astra が該当）。`openrouter-models` の一覧出力の値を使う。
- **旧尺度の値を混ぜない。** 一部だけ取り直すと下限割れの検査が意味を失う。`gemini-3.8-flash` は値が無くなったので、`exception` に「v5.1 では未計測」と書く。
- **`gpt-6.2-sol`（54）の例外は残す。** 換算後の下限 55 にも届かない。`exception` の数値と、単価の倍率の説明を新しい値に直す。
- **Copilot の Sonnet は `claude-sonnet-5.6` にする**（Step 1 で確認済み）。Opus 5.6 は Copilot で使えないので surface を書かない。
- **Cursor の surface は `claude-opus-5-6-high` にする**（Step 1 で一覧と実行を確認済み）。`how` か `note` に、Cursor では 300K 表示であることを書く。`claude-sonnet-5-6-high` も一覧にあるが、今の SSOT に Cursor の Sonnet は無いので足さない。
- `model-selection.md` の Cursor と Copilot の ID の例（`claude-opus-5-5-high`・`claude-sonnet-5.5`）も 5.6 に替える。
- Opus 5.6 の `note` に、30 日のデータ保持が必須であることを書く。
- **Opus の `note` は書き直す。** 「Claude で最安の complex」と「gemini-4-carbon に僅差で負ける」はどちらも成り立たなくなる。Sonnet 5.6 も下限を満たすが、計画・設計の手戻りを避けるため Opus を採る、と書く。Fable 5.2 の指標も 65 から 62 に直し、Opus 5.6 より低いことを書く。
- **`model-selection.md` は ID の置換だけでは誤りになる箇所がある。** Pareto 外の例に挙げた `claude-opus-5-5` は haiku などに替える。`gpt-6.2-sol` の例外にある「astra は 4 倍」も新しい単価で見直す。

## ルール更新ポイント

`maintenance/docs/model-selection.md` に次を書く。

- 「コスパの物差し」: 指標の版が変わると値を直接比べられない。公表された平均の変化分で下限を換算し、全モデルを同じ版で取り直す
- 「役割」または「例外」: Claude の complex は、最安の Sonnet 5.6 ではなく Opus 5.6 を採る（2026-12-22 決定）と、その理由
- 「エイリアスとフル ID」: 対話の Claude Code はエイリアス、SDK 経由で動かすもの（agentflow の claude コア・`claude-docker`・`issue-to-pr`）は完全な ID。今の文は agentflow もエイリアスとしていて、`config.example.toml` の方針と食い違う

## 実行中に判明した変更

- **数値は 2026-12-22 に取り直した。** 指標は概要の表と同じ。単価は `kimi-k3.1-pro` だけ動いた（0.21 / 8.1 → 0.23 / 9.0）が、入力単価でもブレンド単価でも daily の最安のままなので、役割の決定は変えていない。
- **`gemini-4-hydrogen` と `gemini-4-neon` は両軸の Pareto から外れた。** 残す理由を `note` に書いた。
- **「astra は sol の 4 倍」は今の単価でも正しい**ので、文言を残した。
- **未登録の警告は 3 行だった。** Cursor の `claude-opus-5-5-high`（`workflow/agentflow/config.example.toml`）が加わる。Step 3 の置き換え対象に入っている。
- **5.5 の参照の残りは 29 件。** 退役を足したコピーで確かめ、すべて Step 3 の「置き換える」「残す」に入っていた。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 1 項目。この時点の `just models-check` は終了コード 0 で、警告は `claude-opus-5-5`・`claude-sonnet-5-5`・`claude-opus-5-5-high` の未登録の 3 行だけになる（Step 4 で消える）。
