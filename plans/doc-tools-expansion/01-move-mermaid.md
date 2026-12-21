---
type: Plan Step
status: implementing-done
---

# Step 01: writing-mermaid-diagrams を doc-tools へ移動

## やること

`skills/plugins/topics/skills/writing-mermaid-diagrams/` を `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/` へ `git mv` し、パスで参照している箇所と説明文を付け替える。本文の改訂（描画手順の追加）は Step 03 でまとめて行い、ここでは移動と付随修正に留める。

## 読むべきファイル

- 移動の影響範囲
  - `just --justfile maintenance/scripts/justfile skill-tool-impact skills/plugins/topics/skills/writing-mermaid-diagrams/SKILL.md` — 下流スキル・ツール
  - `git grep -n writing-mermaid-diagrams`（アンブレラと `skills/` の両方）— 現状は生成物（`skill-catalog.json`・topics の `CATALOG.md`）と `maintenance/skill-risk/volatility.yaml` の override だけ
- 生成と検査
  - [maintenance/docs/skill-md-commits.md](../../maintenance/docs/skill-md-commits.md) — 移動した SKILL.md が version バンプ検査でどう扱われるか（HEAD に同パスが無い＝新規扱いか）を確認

## 触るファイル

- `skills/plugins/topics/skills/writing-mermaid-diagrams/` → `skills/plugins/doc-tools/skills/writing-mermaid-diagrams/`（移動）
- `skills/plugins/topics/.claude-plugin/plugin.json` — description から「and Mermaid diagrams」を外し、version を `0.2.0` に上げる
- `maintenance/skill-risk/volatility.yaml` — `overrides` のパスを新しい場所へ付け替える（この時点では `low` のまま。描画手順を足す Step 03 で override ごと外す）
- `SKILL.md` — frontmatter のコメント（「このリポジトリに Mermaid 固有の既存スキルはなし」等）を移動後の実態に合わせる。「対象外」節から `artifact-diagramming`（このリポジトリに無いスキル）への言及を消し、言及なしで文が成り立つように書き直す（例: 「Artifact の HTML 内で Mermaid ではなく手描きの inline SVG で図を描く場合は対象外」とだけ書く）。`meta.version` を 1 つ上げる

## 決定事項

- `artifact-diagramming` への言及は削除する（ユーザー判断）。代わりのスキル名は書かない。
- スキル名は変えない。topics 側に転送用の空スキルは残さない（Claude Code はスキル名で解決するため）。
- 生成物（`CATALOG.md`・`skill-catalog.json`・`marketplace.json`）は手で直さず lefthook に任せる。
- `skill-tools.example.yaml` の `install_skills` は SKILL.md のパスで書く形式で、writing-mermaid-diagrams は載っていない（レビューで確認済み）ので触らない。端末ごとの `skill-tools.yaml` への影響は完了時にユーザーへ伝える（概要の「進め方」）。
- 生成物には `skills/README.md` の `skills-plugin-index` 節も含まれる（topics の description から生成）。

## ルール更新ポイント

- なし（パスの付け替えだけ）。

## 進め方

- メインエージェントが直接進める。`skills/` サブモジュールでコミット → アンブレラで `volatility.yaml` とポインタを 1 コミット。
