---
type: Plan Step
status: implementing-done
---

# Step 3: ai-tools-knowledge の対象を足す

> [02-research-ai-tools-generators.md](02-research-ai-tools-generators.md) の調査結果を前提にする。調査結果に合わせて本ステップを更新してから着手する。

## やること

- `refresh_and_diff.py` に 2 つ足す（Step2 で今の設定項目では表せないと分かったもの）。
  - 出力の glob（例: `[[targets.outputs]] glob = "…/copilot-cli-docs/output/commands/*.txt"`）。走らせる前と後で一致したファイルの和集合を比べ、増えたファイルは全文追加、消えたファイルは全文削除の diff にする。state のファイル名は今と同じく出力パスから作る。
  - 初回の扱い: state も出力ファイルも無いときは diff を出さず、取得結果を state に記録して「基準を作成した」と出す（gitignore された `codex-docs`・`antigravity-docs` の初回に全文を変更として拾わない）。
- Step2 で決めた 13 ID（`antigravity-docs`・`agy-cli`・`cline-docs`・`cline-cli`・`codex-docs`・`codex-cli`・`copilot-cli`・`cursor-docs`・`cursor-cli`・`github-copilot-docs`・`kilo-docs`・`kilo-cli`・`ai-chat-apps`）を `targets.toml` に足す。CLI ヘルプ系の出力には `volatile` に `^version:.*$` を、`ai-chat-apps` には `^generated_at:.*$` を既定に加えて書く。`ai-chat-apps` の generator は `args = ["all", "--force"]`。
- `vscode-copilot-docs` は乗せない（LLM による選別で作る excerpt で、上流の取得ではない）。理由を README に残す。
- 前提 CLI が入っている 1 対象（`codex-cli`。この Mac では `codex`・`copilot` が入っている）で、取得 → 要約 → 候補の絞り込み（`ai-tools-knowledge/skills/CATALOG.md`）→ 報告 まで通しで動かす。上流に差分が無ければ絞り込み以降は省き、取得と差分の成否だけ確かめる。

## 読むべきファイル・実行推奨Grep

**設定の書き方を合わせるため（優先度: 高）**

- 読む: `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — Step1 で作った 2 対象の書き方
- 読む: Step2 の調査結果

**候補の絞り込みが成り立つかを確かめるため（優先度: 中）**

- 読む: `skills/plugins/ai-tools-knowledge/skills/CATALOG.md` — ツールごとの `*-docs`・`*-cli-docs`・`*-use` などが description から拾えるか。`hint` に何を書けばよいか

## 触るファイル

### 変更

- `maintenance/plugin/skills/upstream-docs-sync/targets.toml` — 対象の追加
- `maintenance/plugin/skills/upstream-docs-sync/scripts/refresh_and_diff.py` — 出力の glob と、初回（state も出力も無い）の扱い
- `maintenance/plugin/skills/upstream-docs-sync/README.md` — 対象一覧、乗せなかったもの、`glob`・`volatile` の書き方
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md` — 初回に「基準を作成した」と出たときの報告の仕方（中身が変わるなら `meta.version` を上げる）
- `maintenance/docs/skill-improving-meta-skills.md`、`maintenance/docs/skill-risk-maintenance.md` — 対象範囲の説明

## 決定事項・注意点／落とし穴

| 決定                                                                                     | 理由                                                                                   |
| ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| 初回実行の基準は、今の出力ファイル（コミット済みの内容）にする（Step1 の既存動作のまま） | 足したばかりの対象で、過去の差分を全部「変更」として拾わない                           |
| 前提 CLI が無い対象の失敗は、その対象の失敗として報告するだけにする                      | 端末ごとに入っている CLI が違う。失敗で他の対象の処理を止めない（既存の方針）          |
| docs と CLI は別 ID にする（Step2）                                                      | 生成が失敗すると対象の state を更新しない。CLI 未導入で docs 側の基準まで止めない      |
| CLI ヘルプの `version:` 行は volatile にする                                             | CLI を上げただけでヘルプが同じときに差分を出さない。ヘルプが変われば本文の差分で拾える |
| `ai-chat-apps` の記事ごとの `lastmod` は volatile にしない                               | 記事の更新そのものを表す。差分として拾いたい                                           |

- `agy-cli-docs` のコミット済み出力は Windows で作られている（`agy.exe`）。Mac で取り直すと表記だけの差分が出る。報告で「環境差」と分かるようにする（スクリプトで吸収はしない）。
- `ai-chat-apps` の chatgpt 側は 1 秒間隔の巡回で約 1 分かかる。
- 取得スクリプトを `--force` で走らせると、skills サブモジュールの出力ファイルが書き換わる。通しの動作確認で出た変更をコミットするかは、差分を見てから決める（2 段階コミット）。

## ルール更新ポイント

- `maintenance/docs/skill-risk-maintenance.md` の棲み分け表で、対象範囲を「`targets.toml` に載せたもの（cc-knowledge と ai-tools-knowledge）」にする。

## 進め方

- **実行主体**: メインエージェント。通しの動作確認の中の要約・絞り込み・更新は、スキル本文どおりサブエージェントに委ねる。
- **TODO化**: (1) `refresh_and_diff.py` の glob と初回の扱い、(2) 設定の追加と `--list` の確認、(3) 1 対象での通しの確認、(4) 文書の更新、の 4 項目。

## 実行中に判明した変更

- Step2 の結果を反映: `refresh_and_diff.py` の変更（glob・初回の扱い）を必須にし、ID 13 件・volatile の決定・`vscode-copilot-docs` を乗せない判断を「やること」「決定事項」に足した。根拠は [progress/02-research-results.md](progress/02-research-results.md)。
