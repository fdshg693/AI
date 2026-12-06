---
type: Plan Step
status: implementing-in-progress
---

# Step5: state のある対象を取得ありで 1 つずつ回す

## やること

- state のある残り 2 対象を、取得ありで 1 対象ずつ回す。順番は `claude-cli`（小さい） → `claude-code`（大きい）。
  - `codex-cli` は Step2 で既存差分を処理済み。もう一度取得して新しい差分が出たら、このステップの最後に 3 つ目として回す。
- 対象ごとに: `refresh_and_diff.py <ID>` → 手順 4〜7 → 影響のあるスキルを更新 → コミット。
- 各対象の観察（サブエージェント数・モデル・所要時間・判断ミス）を `progress/05-live-run.md` に追記する。

## 読むべきファイル

- `maintenance/plugin/skills/upstream-docs-sync/SKILL.md`（Step4 反映後）
- `skills/plugins/cc-knowledge/skills/CATALOG.md`
- `maintenance/plugin/skills/committing/SKILL.md`

## 触るファイル

- `skills/plugins/cc-knowledge/skills/<影響あり>/SKILL.md`・`README.md`（変更、サブモジュール。`meta.version` を上げる）
- `skills/plugins/*/skills/*/output/*`（変更、サブモジュール。取得スクリプトが書き換える生成物。手編集しない）
- `plans/upstream-docs-sync-dogfood/progress/05-live-run.md`（新規）

## 決定事項

- 1 回の起動で 1 対象。対象ごとにコミットする（サブモジュール → アンブレラ）。差分の出どころを追えるようにするため。
- 1 対象を終えるたびにユーザーに結果を見せ、次の対象へ進むか決める。
- `claude-code` の llms-full.txt が `Oversize` になったら、SKILL.md どおりユーザーに「llms.txt 側の差分（ページ一覧）だけで進めるか」を確認する。
- 注意: 取得を伴う実行は state を書き換える。手順 4〜7 を途中でやめると、その分の上流差分は次回出ない。止めるなら取得の前か、最後までやる。
- 注意: `skills/` はサブモジュールで、他のエージェントが同時に触っている可能性がある。自分が変えたファイルだけ add する。
- 注意: `CATALOG.md` は生成物。frontmatter を変えたスキルがあるときだけ再生成する。

## ルール更新ポイント

- なし（Step6 でまとめて反映する）。

## 進め方

- **実行主体**: メインが起動元、要約・特定・編集は SKILL.md のモデル指定どおりサブエージェント。メインは差分ファイルを直接読まない。
- **TODO化**: 対象 1 件 = 1 TODO = 1 コミット。
