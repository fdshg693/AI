---
type: Plan Step
status: ready
---

# Step2: 全対象のドッグフードと対象スキルの更新

## やること

- 改善後の `/upstream-docs-sync` を対象ごとに回し、影響のある知識スキルを更新する。
- 回した結果（コンテキスト消費、起動したサブエージェント数とモデル、失敗、判断ミス）を記録し、SKILL.md/README.md/targets.toml に戻す。台帳 `maintenance/skill-risk/dogfood.yaml` に `upstream-docs-sync` の判定を `record_dogfood.py`（`maintenance/plugin/skills/skill-dogfooding/scripts/`）で書く。

対象の進め方:

1. 小さい対象から（`codex-cli`・`claude-cli` など CLI ヘルプ系）。既に `temp/upstream-docs-sync/diff/codex-cli/` に差分が 1 つ（約 4.5KB）あるので、まずスクリプトを走らせずに、この差分ファイルを入力にして手順 4〜7 だけ通す。`--no-fetch` でも走らせない（`run_target` は冒頭でその対象の `*.diff` を消し、state と今の出力の比較で作り直すので、既存の差分が消える）。
2. glob で件数の多い `copilot-cli`、サイズの大きい `claude-code`（llms-full.txt 約 9.8MB）で Step1 の束ね・分割が効くか確かめる。起票時点で state があるのは `claude-cli`・`claude-code`・`codex-cli` の 3 対象だけで、他は初回が `Baseline created` になり差分が出ない。上流に差分が無ければ束ね・分割は試せないので、検証用に一時ディレクトリへ state を退避し、古い版の出力（`git log` で過去のコミットから取る）を state に置いて `--no-fetch` で差分を作り、終わったら state を戻す。
   - Haiku の要約の質は、この検証用の差分で起動元が差分を部分的に確かめ（`grep` で `+`/`-` 行のフラグ名・URL を数える程度）、取りこぼしが目立てば手順 4 のモデルを上げる。
3. 残りの docs 系。この Mac に CLI が無い対象（`agy`・`cline`・`cursor agent`・`kilo` など）は `FAILED` になるのが正常で、失敗として報告されるか（前回値が守られるか）だけ確かめる。gitignore された出力の対象（`antigravity-docs`・`codex-docs`）は初回 `Baseline created` になる。

## 読むべきファイル

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（Step1 反映後）
- `maintenance/plugin/skills/upstream-docs-sync/targets.toml`（対象と前提 CLI）
- `skills/plugins/cc-knowledge/skills/CATALOG.md`、`skills/plugins/ai-tools-knowledge/skills/CATALOG.md`（候補絞り込みの入力）
- `maintenance/plugin/skills/committing/SKILL.md`（サブモジュール `skills/` の 2 段階コミット）
- `maintenance/docs/skill-risk-maintenance.md`（台帳の書き方）

## 触るファイル

- `skills/plugins/cc-knowledge/skills/<影響あり>/SKILL.md`・`README.md`（変更、サブモジュール）: 対象スキルの更新。`meta.version` を上げる
- `skills/plugins/*/skills/*/output/*`（変更、サブモジュール）: 取得スクリプトが書き換える生成物。手編集しない
- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`・`README.md`・`targets.toml`（変更）: ドッグフードで分かったことの反映
- `maintenance/skill-risk/dogfood.yaml`（変更）: `record_dogfood.py` で書く。手編集しない

## 決定事項

- 1 回の起動で 1 対象。対象ごとに区切ってコミットする（差分の出どころを追えるように）。
- 環境差だけの差分（`agy.exe`/`agy`）や `fetched_at` だけの差分は更新理由にしない（スキルの制約どおり）。
- 注意: 取得を伴う実行は state を書き換える。手順 4〜7 を途中でやめると、その分の上流差分は次回出ない。止めるなら state を書き換える前（`--no-fetch` で確認）か、最後までやる。
- 注意: `skills/` はサブモジュール。中でコミット → アンブレラでポインタ更新の 2 段階。他のエージェントが同時に `skills/` を触っている可能性があるので、自分が変えたファイルだけ add する。
- 注意: `temp/upstream-docs-sync/diff/<ID>/` は同じ端末の別セッションと共有。同じ対象を同時に回すと差分を消し合うので、回す前に他のセッションが同じ対象を扱っていないか確かめる。
- 注意: `CATALOG.md` は生成物。frontmatter を変えたスキルがあるときだけ再生成する。

## ルール更新ポイント

- `upstream-docs-sync/README.md`: ドッグフードで分かった落とし穴（対象ごとの所要時間、失敗しやすい対象、モデル割り当ての見直し結果）。
- `targets.toml` の `hint`・`volatile`: 誤検出・取りこぼしがあった対象だけ直す。

## 進め方

- **実行主体**: メインがスキルを起動し、スキルの手順どおり要約・特定・編集はサブエージェント（Step1 で決めたモデル）。メインは起動元として振る舞い、差分ファイルを直接読まない。
- **TODO化**: 対象 1 件 = 1 TODO = 1 コミット（サブモジュールとアンブレラ）。最後に「スキルへの反映」を 1 TODO。
