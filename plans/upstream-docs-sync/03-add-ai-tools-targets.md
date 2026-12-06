---
type: Plan Step
status: planning-breakdown
---

# Step 3: ai-tools-knowledge の対象を足す

> [02-research-ai-tools-generators.md](02-research-ai-tools-generators.md) の調査結果を前提にする。調査結果に合わせて本ステップを更新してから着手する。

## やること

- Step2 の表をもとに、ai-tools-knowledge の各ツールを `targets.toml` に足す。乗せないと決めたものは理由を README に残す。
- 前提 CLI が入っている 1 対象（例: `codex`）で、取得 → 要約 → 候補の絞り込み（`ai-tools-knowledge/skills/CATALOG.md`）→ 報告 まで通しで動かす。上流に差分が無ければ絞り込み以降は省き、取得と差分の成否だけ確かめる。

## 読むべきファイル・実行推奨Grep

**設定の書き方を合わせるため（優先度: 高）**

- 読む: `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — Step1 で作った 2 対象の書き方
- 読む: Step2 の調査結果

**候補の絞り込みが成り立つかを確かめるため（優先度: 中）**

- 読む: `skills/plugins/ai-tools-knowledge/skills/CATALOG.md` — ツールごとの `*-docs`・`*-cli-docs`・`*-use` などが description から拾えるか。`hint` に何を書けばよいか

## 触るファイル

### 変更

- `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — 対象の追加
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` — Step2 で、今の設定項目で表せない形（例: 複数スクリプトを順に走らせる）が見つかった場合だけ
- `maintenance/plugin/skills/upstream-docs-sync/README.md` — 対象一覧と、乗せなかったもの
- `maintenance/docs/skill-improving-meta-skills.md`、`maintenance/docs/skill-risk-maintenance.md` — 対象範囲の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                     | 理由                                                                          |
| ---------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- |
| 初回実行の基準は、今の出力ファイル（コミット済みの内容）にする（Step1 の既存動作のまま） | 足したばかりの対象で、過去の差分を全部「変更」として拾わない                  |
| 前提 CLI が無い対象の失敗は、その対象の失敗として報告するだけにする                      | 端末ごとに入っている CLI が違う。失敗で他の対象の処理を止めない（既存の方針） |

- 取得スクリプトを `--force` で走らせると、skills サブモジュールの出力ファイルが書き換わる。通しの動作確認で出た変更をコミットするかは、差分を見てから決める（2 段階コミット）。

## ルール更新ポイント

- `maintenance/docs/skill-risk-maintenance.md` の棲み分け表で、対象範囲を「`targets.toml` に載せたもの（cc-knowledge と ai-tools-knowledge）」にする。

## 進め方

- **実行主体**: メインエージェント。通しの動作確認の中の要約・絞り込み・更新は、スキル本文どおりサブエージェントに委ねる。
- **TODO化**: (1) 設定の追加と `--list` の確認、(2) 1 対象での通しの確認、(3) 文書の更新、の 3 項目。
