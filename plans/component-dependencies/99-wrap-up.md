---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [x] skill-tools はサブエージェントを配れない。`proposing-flow` をスキルだけで入れると動かないが、それを宣言する項目も無い（計画時） → 報告のみ。計画時から対象外
- [x] Windows では、このプランと関係なく前から落ちるテストがある（Step 1）。`tools/skill-tools/tests` の `test_tool_entry_uses_the_readme_for_lexical_text_only`（改行が CRLF になる）と `test_concurrent_appends_keep_every_line`（同時追記で `Permission denied`）、`maintenance/scripts/tests/test_upstream_docs_sync.py` の 7 件（期待値のパス区切りが `/`） → 別のプランへ: [windows-tests-and-vault-sample](../windows-tests-and-vault-sample.md)
- [x] `claude-code-memory` スキルの本文が、今は無い `configuring-settings` スキルを案内している（59 行目。`claude-settings` の旧名と思われる）（Step 2） → 別のプランへ: [skill-gh-pr-and-stale-names](../skill-gh-pr-and-stale-names.md)
- [x] `gh-pr` スキルは、GitHub の remote が無いリポジトリで読み込めず、fork からの PR 作成にも対応していない（Step 6。根拠は [progress/06-trial.md](progress/06-trial.md)） → 別のプランへ: [skill-gh-pr-and-stale-names](../skill-gh-pr-and-stale-names.md)
- [x] `review` スキルの本文が、今は無い `pr-check` スキルを案内している（`gh-pr` の旧名と思われる）（Step 6） → 別のプランへ: [skill-gh-pr-and-stale-names](../skill-gh-pr-and-stale-names.md)
- [x] GitHub source は、`GITHUB_TOKEN` が無いと 1 回も導入できない。1 回に 164〜196 リクエストかかり、未認証の上限は 1 時間に 60 回（Step 7） → 別のプランへ: [skill-tools-github-requests](../skill-tools-github-requests/rough/01-initial-idea.md)
- [x] GitHub から入れた skill-tools で `--version` が落ちる（Step 7） → このプランで対応: 0.31.4

## 完了記録

2026-12-26。Step 1〜7 を終えた。

- **できたこと**: `skills install` は必須のスキルとフックを、`templates install` は同梱の部品も入れる。欠けた部品は `status` で分かり、同じ `install` で直る。`repo-workflows.yaml` と `skill-tools workflows` は廃止した。
- **検証**: `tools/skill-tools/tests` が 1343 件通過、4 件スキップ（mac）。GitHub source での導入は [Step 7](07-publish.md) のとおり。
- **計画との差分**: `gh-pr` は `oss-notes` に同梱しなかった（Step 6）。`--version` の修正を Step 7 に足した。
- **未公開**: 0.31.4（`--version` の修正）はまだ push していない。次の PR で `main` に入れる。
