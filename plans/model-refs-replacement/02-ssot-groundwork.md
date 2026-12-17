---
type: Plan Step
status: planning-breakdown
---

# Step 2: `registry/models.yaml` の整備

## やること

Step1 の結論を SSOT に入れる。置き換え作業（Step3〜6）で使う置き換え先 ID を SSOT から引ける状態にし、`allow` に入れると決めた記録類を外して、`just models-check` の件数を「本当に直すべきもの」だけにする。

## 読むべきファイル・実行推奨Grep

**SSOT と検査の仕様を確認するため（優先度: 高）**

- 読む: `registry/models.yaml` — 冒頭コメント（`surfaces`・`allow`・`exception` の意味）
- 読む: `maintenance/docs/model-selection.md` — 「検査」節の表と `allow` の書き方、surface の `verified_at` の運用
- 読む: `maintenance/scripts/check/check_model_refs.py` — `_PATTERNS`（検出漏れを直す場合）、`roles` が空のモデルの扱い（`exception` があれば下限検査を飛ばす）

**影響範囲を確認するため（優先度: 中）**

- 読む: `maintenance/scripts/check/model_refresh_report.py` — 役割外のモデルを足したときにレポートが壊れないか
- 読む: `maintenance/scripts/check/test_check_model_refs.py`・`test_model_refresh_report.py` — パターンや `roles` の扱いを変えたら足すテストの書き方

## 触るファイル

### 変更

- `registry/models.yaml` — `allow` の追加（testdata・日付付き記録・ログ例など Step1 で決めたもの）、`openai-api`／`google-api` の surface 追加（確認できたものだけ `verified_at` 付き）、役割外モデル（埋め込み・画像生成）を載せると決めた場合はその項目
- `maintenance/docs/model-selection.md` — 新しい surface の core 名と、役割外モデルの扱いを追記
- `maintenance/scripts/check/check_model_refs.py`・`test_check_model_refs.py` — Step1 で旧命名（`claude-3-7-sonnet-*` など）の検出を足すと決めた場合のみ

## 決定事項・注意点／落とし穴

| 決定                                                                                                        | 理由                                                          |
| ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| `allow` はできるだけ `ids` で限定する。パス全体を外すのはテストデータ（`**/testdata/**`）だけ               | パス全体を外すと、そのファイルに後から入った退役 ID も見逃す  |
| `allow` に足したパスは、どれも追跡ファイルに当たることを `just models-check` の「古い allow」警告で確かめる | グロブの書き間違いは黙って何も外さない                        |
| 検出パターンを足すと未登録・退役の件数が増える。増えた分は Step1 の仕分け表に追記してから先へ進む           | Step3〜6 の範囲が実行時にずれるのを防ぐ                       |
| `retired` はこのステップでは足さない                                                                        | 置き換え前に足すとエラーが一斉に増える（overview の決定事項） |

- `models.yaml` の冒頭コメントは英語。追記も英語で書く。

## ルール更新ポイント

- `maintenance/docs/model-selection.md`: 「surface の core 一覧」に `openai-api`・`google-api` を足し、「役割外のモデル」の扱い（Step1 の結論）を 1 段落で書く。

## 進め方

- **実行主体**: メインエージェント。
- **TODO化**: 「allow の追加」「surface の追加」「役割外モデル（必要なら）」「検出パターン（必要なら）」を各 1 TODO、まとめて 1 コミット（アンブレラ）。最後に `just models-check --warn-only` の件数を progress に残す。
