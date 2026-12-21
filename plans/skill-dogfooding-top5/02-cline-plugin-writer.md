---
type: Plan Step
status: implementing-in-progress
---

# Step 2: cline-plugin-writer の周回

## やること

`skills/plugins/ai-tools-knowledge/skills/cline-plugin-writer/SKILL.md`（Cline の AgentPlugin を作る・直すメタスキル。参照ファイル `plugin-reference.md` 付き）を [skill-dogfooding](../../maintenance/plugin/skills/skill-dogfooding/SKILL.md) の 2〜5 節で 1 周する。

シナリオ案:

1. スキル名なし: 「Cline に、ファイル保存のたびにリンターを走らせるカスタムツールを足したい。Plugin・Skill・Rule のどれで作るべきか決めて、作るならマニフェストの雛形を出して」
2. 中心の手順: 「scratch に Cline プラグインの最小構成（`package.json` の `cline` フィールド + スラッシュコマンド 1 つ）を作って」— 書き込みは作業ディレクトリ（scratchpad）の中だけ

## 読むべきファイル・実行推奨Grep

**シナリオを作るため（優先度: 高）**

- 読む: 対象 `SKILL.md`（175 行）と `plugin-reference.md` — マニフェストのフィールド名、フック名、イベント名を控える

**依存先の変化を確かめるため（優先度: 中）**

- 実行: `git -C skills log --oneline -- plugins/ai-tools-knowledge/skills/cline-skill-writer plugins/ai-tools-knowledge/skills/cline-rule-writer plugins/ai-tools-knowledge/skills/cline-docs plugins/ai-tools-knowledge/skills/cline-sdk-docs`（ランキングが挙げた 2 件に加え、`requires_skills` の `cline-rule-writer` と、`@cline/sdk` を扱う `cline-sdk-docs`）
- 確認: `cline-docs/output/` の取得日時（gitignore で端末ごと。古ければ取り直してから比べる）
- Grep: `cline-docs/output/llms-full.txt` で `AgentPlugin`・`"cline"`・`plugin` — `plugin-reference.md` のフィールドが現行の公式ドキュメントにあるか

## 触るファイル

### 変更（`needs-fix` のときだけ）

- `skills/plugins/ai-tools-knowledge/skills/cline-plugin-writer/SKILL.md` — 修正と `meta.version` のバンプ（1.0.0 → 1.0.1）
- `skills/plugins/ai-tools-knowledge/skills/cline-plugin-writer/plugin-reference.md` — 古いフィールド・API 名の修正
- `maintenance/skill-risk/dogfood.yaml` — 必ず

## 決定事項・注意点／落とし穴

| 決定                                                                                                                                   | 理由                                                                                                       |
| -------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- |
| `--plugin-dir skills/plugins/ai-tools-knowledge`、`--expect-skill cline-plugin-writer`                                                 | 最初の `.claude-plugin/plugin.json`                                                                        |
| シナリオ 2 だけ `--allow "Write(./**)" --allow "Edit(./**)"` を足す（作業ディレクトリは scratchpad）                                   | 雛形を実際に書かせて、参照どおりに書けるかを見る。パスを付けないと絶対パスで作業ディレクトリの外にも書ける |
| 雛形の妥当性は公式ドキュメント（`cline-docs` のスナップショット + 現行版）と突き合わせる。`npm install` などで実際に動かすことはしない | 実行環境を作るコストが周回の範囲を超える                                                                   |

- `meta.status: experimental`。現行の Cline に AgentPlugin の仕組み自体が残っているかを最初に確かめる。仕組みごと無くなっていたら、このステップを止めてユーザーに確認し、`deprecated` にするなら影響範囲（カタログ・`ai-tools.yaml`・ランキングからの除外。[changing-skills-and-tools](../../maintenance/plugin/skills/changing-skills-and-tools/SKILL.md)）を書いてプランを直してから進める。
- 走らせた後は `git -C skills status` とアンブレラの `git status` で、作業ディレクトリの外が書き換わっていないか確かめる（変わっていたら `git checkout --` で戻す）。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メインのエージェント。
- **TODO化**: 依存先の変化と cline-docs スナップショットの確認 + 概要「進め方」の共通 TODO。
