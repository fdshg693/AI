---
type: Plan
status: planning-breakdown
steps:
  stale-skill-names: todo
  gh-pr-repositories: todo
  wrap-up: todo
---

# スキルの古い案内と gh-pr の対応範囲の修正 実装プラン

部品の依存を整理している間（2026-12-24）に見つかった、以前からある問題を直す。2 つのステップは独立している。

## やること

- **stale-skill-names**: 今は無いスキル名の案内を直す。
  - `claude-code-memory` の `configuring-settings` → `claude-settings`
  - `review` の `pr-check` → `gh-pr`
- **gh-pr-repositories**: `gh-pr` スキルを次の場合にも使えるようにするか、対応しないと明記する。
  - GitHub の remote が無いリポジトリ: 読み込み時の `gh repo view` が失敗し、スキル自体が読み込めない（試して確認）。
  - fork からの PR: `pr-create.py` が `gh pr create --head <branch>` を呼び、fork で要る `<user>:<branch>` の形にしない（コードを読んで判断。実際の fork では試していない）。

## 読むべきファイル・実行推奨Grep

**古い名前の消し漏れを防ぐため（優先度: 高）**

- Grep: `configuring-settings|pr-check`（`skills/`。2026-12-26 の時点で上の 2 か所だけ）

**gh-pr の直し方を決めるため（優先度: 高）**

- 読む: `skills/plugins/coding/skills/gh-pr/SKILL.md` — 読み込み時に実行するコマンド
- 読む: `skills/plugins/coding/skills/gh-pr/pr-create.py`・`pr_common.py` — head の渡し方と、`-R` の扱い

## 触るファイル

- 変更: `skills/plugins/cc-knowledge/skills/claude-code-memory/SKILL.md`・`skills/plugins/coding/skills/review/SKILL.md`
- 変更: `skills/plugins/coding/skills/gh-pr/` の `SKILL.md`・`pr-create.py`・`README.md`

## 決定事項・注意点

- `SKILL.md` を変えたら `meta.version` も上げる。
- 未決定: `gh-pr` を fork に対応させるか、対象外と明記するだけにするか。
- `oss-notes` テンプレートは、この 2 点を理由に `gh-pr` を同梱していない。直っても、メモ用リポジトリで開くと対象の OSS を見ない問題は残るので、同梱は自動では戻さない。

## ルール更新ポイント

- なし。

## 進め方

- **実行主体**: メイン。
- 着手する前に `gh-pr` の方針を決め、[plan-writing.md](guides/plan-writing.md) のプランレビューを 1 回受けて `ready` にする。
- 検証: 上の Grep が 0 件になる。remote の無いリポジトリで `gh-pr` が読み込める。

## 報告事項

## 完了記録
