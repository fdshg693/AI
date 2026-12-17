---
type: Plan Step
status: implementing-done
---

# Step 6: 規約文書・メンテ用スキル・索引

> [00-overview.md](00-overview.md) の続き。

## やること

1. 静的解析の仕組みを `maintenance/docs/` の概念ドキュメントにまとめる。
2. 「リファクタ対象を探す → レポートを読む → 着手する」流れを `maintenance/plugin` のスキルにし、既存スキルからルーティングする。
3. 索引（`maintenance/docs/index.md`、meta スキル）を更新する。

## 読むべきファイル・実行推奨Grep

**新しい概念ドキュメント・スキルの足し方を確かめるため（優先度: 高）**

- 読む: `maintenance/docs/AGENTS.md`、`maintenance/docs/skill-improving-meta-skills.md` — OKF frontmatter、`index.md`、meta スキルのルーティング
- 読む: `maintenance/plugin/skills/changing-skills-and-tools/SKILL.md` — スキル追加時の手順（`meta` フィールド、版）
- 読む: `maintenance/plugin/skills/exploring-this-repo/SKILL.md`、`maintenance/plugin/skills/meta/SKILL.md` — どこからルーティングするか
- 読む: `maintenance/plugin/README.md` — 保守用プラグインのスキル一覧

## 触るファイル

- 新規: `maintenance/docs/static-analysis.md` — 採用ツールと役割、スコアの意味、除外と whitelist の決め方、ゲートにしていない理由
- 新規: `maintenance/plugin/skills/finding-refactor-targets/SKILL.md`（名前は既存スキルの命名に合わせて確定）
- 変更: `maintenance/docs/index.md` — `okf_docs` で再生成（手編集しない）
- 変更: `maintenance/plugin/skills/exploring-this-repo/SKILL.md`、`maintenance/plugin/skills/meta/SKILL.md`、`maintenance/plugin/README.md`
- 変更（判断次第）: `AGENTS.md` の「テクニック」節
- 変更（判断次第）: 各サブモジュールの `.links.yaml` — サブモジュール単体で開いたときにもスキルを使えるようにする場合（2 段階コミット）

## 決定事項・注意点／落とし穴

- `maintenance/plugin` は配布しないので、`registry/ai-tools.yaml`・マーケットプレイスには載せない
- スキルを足す・変えると `meta.version` の更新と meta フィールドの補完が要る（`skill-version-bump`、`skill-meta-fields-fill`）
- スキル本文に採用ツールの使い方を重複させない。ツールの設定・規約は `static-analysis.md` を正本にし、スキルは「いつ・どう流して、レポートのどこから読むか」だけにする
- スキルの届け方: `maintenance/plugin` のスキルは、AGENTS.md からのパス参照か、サブモジュールの `.links.yaml` で `.claude/skills/` にリンクして届く。リファクタの主な対象は `agent-compat`・`tools` なので、サブモジュール単体で開いたときにも使えるようにするかをここで決める（`just analyze` 自体はアンブレラでしか動かないので、リンクしても案内だけになる点も考える）
- `static-analysis.md` には、`git ls-files` ベースのため未追跡のファイルが対象外になることと、`uv sync` 後の初回実行が遅いことも書く
- `static-analysis.md` とスキルに、Step5 で入ったレポートの使い方を書く: `just analyze` の引数（`--report-only` で collector を回さずにレポートだけ作り直す、`--since`、`--top`、`--category`、`--category-limit`）、`report.md` の構成（概要と「解析しなかったもの」→ ファイル・関数のホットスポット → カテゴリ別。`intentional-copy` は末尾、knip の「要確認」）、`report.json` に全指摘があること。スコア式（ファイルは正規化した変更回数×認知的複雑度の合計、関数は認知的複雑度×ファイルの変更回数、指摘は根拠の列でスコアに足さない）と、履歴が半年を超えたら既定の期間を直近 6 か月にする予定も書く
- 変更回数はコード以外（`.md`・`.yaml` 等）も数えている（最大 81）。スコアは lizard が関数を返すファイル（Python・TS/JS）にしか付かないので順位には影響しない、と文書に書く
- codegraph（`codegraph_explore`）との役割分担を書く: codegraph は「この箇所の呼び出し関係・影響範囲」、静的解析レポートは「どこを直すべきか」の一覧

## ルール更新ポイント

- `maintenance/docs/static-analysis.md`（本ステップ、新規）
- `AGENTS.md`（本ステップ、判断次第）: スキルのルーティングで足りない場合だけ 1 行足す

## 実行中に判明した変更

- 2026-12-17（Step6 完了）: スキル名を `finding-refactor-targets` に確定。`.links.yaml`・`AGENTS.md` は変えない判断をした。詳細は [progress/06-implementation-notes.md](progress/06-implementation-notes.md)。
- 2026-12-17（Step5）: レポートの引数・構成・スコア式を文書に書く旨を決定事項に足した。

## 進め方

- **実行主体**: メインエージェントが進める。
- **TODO化**: (1) 概念ドキュメント、(2) スキルとルーティング、の 2 項目。
