---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

手順は[plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)に従う。

## 報告事項

- [x] skill-tools はサブエージェントを配れない。`proposing-flow` をスキルだけで入れると動かないが、それを宣言する項目も無い（計画時） → 報告のみ（配布は対象外と決めた。`proposing-flow` は同梱していない）
- [x] Windows では、このプランと関係なく前から落ちるテストがある（Step 1）。`tools/skill-tools/tests` の `test_tool_entry_uses_the_readme_for_lexical_text_only`（改行が CRLF になる）と `test_concurrent_appends_keep_every_line`（同時追記で `Permission denied`）、0.31.0 で増えた `test_upstream.py` の 5 件（テストが CRLF で書いたファイルを LF のハッシュと比べる。動作の不具合ではない）、`maintenance/scripts/tests/test_upstream_docs_sync.py` の 7 件（期待値のパス区切りが `/`） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] `claude-code-memory` スキルの本文が、今は無い `configuring-settings` スキルを案内している（59 行目。`claude-settings` の旧名と思われる）（Step 2） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] `gh-pr` スキルは、GitHub の remote が無いリポジトリで読み込めず、fork からの PR 作成にも対応していない（Step 6。根拠は [progress/06-trial.md](progress/06-trial.md)） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] `review` スキルの本文が、今は無い `pr-check` スキルを案内している（`gh-pr` の旧名と思われる）（Step 6） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] `skill-tools --version` は、`git+https` で入れた版だと `pyproject.toml` が見つからず `FileNotFoundError` で落ちる（0.31.0 と 0.23.7 で確認。このプランより前から。この端末に入れてある版では起きない。`cli/__init__.py` の `tool_version`）（Step 7） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] GitHub source は未認証だと、`skills install` や `templates install` を数回試すだけで API の上限に当たる。`GITHUB_TOKEN` の案内は README に無い（Step 7） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)
- [x] Windows で落ちるテストがもう 1 件ある。`test_hooks_upstream.py` の `test_patch_maps_paths_to_the_modules`（`git apply --check` が失敗。このプランではなく `hooks upstream` の追加で入ったテスト。原因は未確認）（Step 99） → 別のプランへ: [skill-tools-followups](../skill-tools-followups/rough/01-initial-idea.md)

## 完了記録

- **完了範囲**: 要件の 5 項目すべて。スキルの必須（`needs_skills`・`needs_hooks`）とテンプレートの同梱（`[bundle]`）を宣言でき、`install` で一緒に入り、不足は `status` で分かり、再実行で直る。`repo-workflows.yaml` と `skill-tools workflows` は廃止した。必須を宣言したスキルは 4 件、同梱を宣言したテンプレートは 3 件（`plans`・`oss-notes`・`spoken-script`）。`main` に公開済み。
- **検証結果**: GitHub source での導入と `status` を確認した（Step 7）。2026-12-25 に Windows で、名前の検査（`skill-needs-check`）と `check_template_versions.py` がエラー 0。テストは `tools/skill-tools` が 1254 件成功・8 件失敗、`maintenance/scripts` が 459 件成功・7 件失敗。失敗はすべて上の報告事項にあるもの。
- **計画との差分**: 各ステップの「計画との差分」のとおり。大きいものは、`gh-pr` を `oss-notes` の同梱から外したこと（Step 6）と、公開が別の PR で済んでいたこと（Step 7）。
