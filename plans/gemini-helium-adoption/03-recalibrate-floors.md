---
type: Plan Step
status: implementing-done
---

# Step 3: 下がった指数に合わせて役割の下限を見直す

## やること

- 役割の下限を simple 32 / daily 42 / complex 56 に直す（2026-12-20 にユーザーが決定。今は 35 / 45 / 58）。
- 採用モデルの `evaluated` をすべて今の値に写し直し、`reviewed_at` を更新する。

### 下限の根拠

採用モデルの intelligence（12-17 の写し → 12-20）。

| 役割    | モデルと変化                                                                                                   |
| ------- | -------------------------------------------------------------------------------------------------------------- |
| simple  | `deepseek-v4.1-flash` 41 → 38、`claude-haiku-5-5` 37 → 34                                                      |
| daily   | `claude-sonnet-5-5` 55 → 52、`gpt-6.1-terra` 51 → 47、`kimi-k3.1-pro` 47 → 43                                  |
| complex | `gpt-6.3-astra` 64 → 61、`gemini-4-neon` 62 → 59、`claude-opus-5-5` 59 → 55、`gpt-6.2-sol` 57 → 54（今も例外） |

指数の目盛りが動いた分だけ下げ、採用の判断は動かさない。この値と helium の採用を入れた SSOT で月次レポートのコードを動かすと、要見直しは出なかった（2026-12-20）。

- simple と daily は顔ぶれが変わらず、例外も増えない。`gemini-3.8-flash`（前の値で 31）は、今と同じく例外のまま残る。
- complex は入力単価軸・出力単価軸とも `gemini-4-neon` が最安のまま。`claude-opus-5-5`（55）には `exception` が要る。
- complex を 55 にすると、opus は例外なしで残るが、helium（55）が最安になる。helium の coding agent の指数は 50 で、opus（58）や neon（59）と開きがあるので採らない。

## 読むべきファイル・実行推奨Grep

**下限を書いている場所を確認するため（優先度: 高）**

- 読む: `registry/models.yaml` の `roles`・`evaluated`・`exception`
- 読む: `maintenance/docs/model-selection.md` の「役割」「例外」「更新手順」
- Grep: `min_intelligence|intelligence` と下限の数値（全サブモジュール） — ほかに写しが無いか

**値の取り方をそろえるため（優先度: 中）**

- 読む: `tools/openrouter/src/core/pricing.ts` — 単価は override を含む最大値で、API の基本単価とは違う

## 触るファイル

- 変更: `registry/models.yaml` — `roles`、全モデルの `evaluated`、opus の `exception`、数値を引いている `exception`・`note`、`reviewed_at`
- 変更: `maintenance/docs/model-selection.md` — 役割の表、例外の一覧、更新手順

## 決定事項・注意点／落とし穴

- **helium を採用しなかった場合**は、上の試算が成り立たない。月次レポートは daily の最安を見るが、下限 42 なら kimi が最安なので、helium が無くても要見直しは出ない見込み。レポートで確かめる。
- `claude-opus-5-5` の `note`（`gemini-4-carbon` にわずかに負ける）は今の値に合わない。carbon も opus も 55 で、helium のほうが安い。書き直す。
- **改定が原因というのは推測**。着手時に指数を取り直し、値がまだ動いているなら確定を待つ。
- `gemini-3.8-flash` は OpenRouter に intelligence が出なくなった。前の値と評価日を残し、取り直せなかったことを `note` に書く。
- `openrouter-models compare` は Pareto 上のモデルしか返さない。それ以外は Models API の値と、`pricing.ts` と同じ最大値の単価を使う。
- `claude-sonnet-5-5` は helium に押されて Pareto から外れた。Claude Code の既定としては替えないので、`evaluated.pareto` を空にして理由を `note` に書く。

## ルール更新ポイント

- `maintenance/docs/model-selection.md` の「更新手順」: 採用モデルの指数が一律に動いたら、入れ替えより先に下限の目盛りを直すと書く。

## 進め方

- **実行主体**: メインエージェント。着手時に指数を取り直し、上の根拠が崩れていたらユーザーに確かめる。
- **TODO化**: アンブレラの 1 コミットで 1 項目。
- **検証**: `just models-check`（下限割れの警告が無い）と `just models-refresh-report`（要見直しが出ない）。`model-refresh` の issue が開いていれば閉じてよいかを確かめる。
