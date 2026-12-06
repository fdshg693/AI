# Step1 実装メモ

## 出力の形（`--no-fetch`）

- `claude-cli`・`claude-code` の本物の state は今の出力と同じで差分 0。出力は 7 行（skills_dir・catalog・hint・Fetch・Diff folder・Semantic changes）。
- `codex-cli` は既存の差分（Step2 で使う）を消さないよう走らせていない。

## 分割・束ねの検証（scratch の state）

`refresh_and_diff.py` を import し、`skill_dir` を scratch に、`DIFF_DIR_RELATIVE` を `temp/upstream-docs-sync-selftest` に差し替えて `run_target(..., fetch=False)` を呼んだ。終わったら `temp/upstream-docs-sync-selftest` を消した。

```python
import refresh_and_diff as r
r.skill_dir = lambda: SCRATCH          # targets.toml を SCRATCH にコピーしておく
r.DIFF_DIR_RELATIVE = Path("temp/upstream-docs-sync-selftest")
root = r.find_repo_root()
targets = {t.id: t for t in r.load_targets(root)}
r.run_target(targets["claude-code"], root, fetch=False)
```

| ケース                | 用意した state                                                  | 結果                                                                                                      |
| --------------------- | --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------- |
| `claude-code`         | `skills/` の `42b8c2a`（2026-11-10）の llms.txt / llms-full.txt | llms-full.txt の差分 15.5MB → 85 片（最大 200,019B）で `Oversize`。束は llms.txt の差分 1 つ（101KB）だけ |
| hunk 分割前           | 同上                                                            | 単一 hunk が最大 4.3MB・1.7MB・1.5MB。hunk 境目だけの分割では足りない → 行境界で切る方式に変更            |
| `copilot-cli`（glob） | 全 74 ファイルの先頭行を落とし末尾に 1 行足した版 + manifest    | 74 差分・39KB → 束 1 つ。標準出力は大きい 5 件だけ                                                        |
| 生成失敗              | 存在しないスクリプト                                            | `FAILED (1)` と末尾（`script not found`）だけ出し、state を作らない                                       |
| `split_hunk` 単体     | 2000 行中 2/3 を変えた diff を 5KB で分割                       | 7 片。各片の `@@` の行数が本文と一致し、全片の本文を繋ぐと元に戻る                                        |

## 判断メモ

- 束ファイルは絶対パスにした。サブエージェントに索引を解釈させずに済み、起動元もパスを渡すだけになる。
- `Oversize` の片は束に入れない（束番号 `-`）。要約させると決めたときは索引の `-` の片ごとに起動する（SKILL.md 手順 4）。専用フラグは足していない。
- 1 片の上限はヘッダ分を見込んでいるが、`@@` ヘッダの付け直しで十数バイト超えることがある（200,019B）。要約役の入力としては問題ないので許容した。

## 完了記録

- 範囲: `refresh_and_diff.py` の出力圧縮・分割・束ね・索引、SKILL.md 手順 2・4〜6 と制約（`meta.version` 1.2.0 → 1.3.0）、README の「差分の書き出し」「サブエージェントのモデル」「`aim`/`aim2` を使わない理由」「保守時の原則」。
- 検証: 上の表。`check_skill_version_bump` 通過、README は prettier 済み。
- 計画との差分: hunk の途中で切らない → 上限超えの hunk は行境界で切る（01 の「実行中に判明した変更」）。
