# Step4 実装メモ（スキルへの反映）

## 反映したもの

| 観察（出どころ）                                            | 反映先                                                                                          |
| ----------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| 本文だけの言及をカタログで拾えない（Step2）                 | SKILL.md 手順 5-1 に `skills_dir` の `rg -l` を追加。README「保守時の原則」                     |
| Haiku が条件付き候補を更新対象に混ぜる（Step2）             | SKILL.md 手順 5 の出力を「更新対象・要確認・対象外」の 3 区分にし、要確認を sonnet の読み直しへ |
| 特定役が上流の一次情報を確かめて判断が確定した（Step2）     | SKILL.md 手順 5-2 に「`--help`・設定スキーマ・SDK の型を確かめてよい。根拠に書く」              |
| CLI の値の変化を SDK・設定へ広げない（Step2）               | SKILL.md 手順 5-2、README「保守時の原則」、`targets.toml` の `codex-cli` の `hint`              |
| 新フラグが無いのは「書き足せる」であり古くない（Step2）     | SKILL.md 手順 5-2                                                                               |
| 説明文の意味の変化が漏れる・表記だけの変更はノイズ（Step3） | SKILL.md 手順 4 の指示                                                                          |
| 「largest N」が Oversize の片で埋まる（Step3）              | `refresh_and_diff.py`（束に入る差分から選ぶ）、SKILL.md 手順 2・README「差分の書き出し」の文言  |
| モデル割り当ての見直し（Step2・3）                          | 変更なし。根拠を README「サブエージェントのモデル」に記録                                       |

`SKILL.md` の `meta.version` は 1.3.0 → 1.4.0。

## 検証

- `refresh_and_diff.py`: Step3 と同じ scratch の state（`skills/` の `42b8c2a` の llms.txt / llms-full.txt）で `claude-code` を `--no-fetch` 相当で実行。`largest 1 bundled of 86 (Oversize parts excluded; ...)` の下に `claude-code-docs-output-llms-txt.diff (101KB)` が出た（変更前は llms-full.txt の片 5 つ）。`temp/upstream-docs-sync-selftest/` は削除済み。
- 本物の `claude-cli` を `--no-fetch` で実行し差分 0（state は書き換えない）。
- `check_skill_version_bump` 通過、README・SKILL.md は prettier 済み。

## 完了記録

- 範囲: 上の表のとおり。
- 検証: 上の「検証」。
- 計画との差分: 差分なし。
