---
type: Plan Step
---

# 最後のステップ: 報告と削除の確認

> [00-overview.md](00-overview.md) の最後のステップ。手順は [plan-execution.md「完了後の後片付け」](../guides/plan-execution.md#完了後の後片付け最後のステップ)。

## 報告事項

- [x] `README_EN.md` と `CONTRIBUTING.md` のサブモジュール一覧に `experiments` が無い（プラン作成時） → このプランで対応（Step 2）
- [x] `ai-chat-apps` の機能マップの最終確認日が 2026-11-18 で、30 日を過ぎている。ChatGPT の GPTs（2026-12-11）と Gemini の Gems（2026-12-17）の廃止予定日も過ぎた（プラン作成時） → 別のプランへ: `chat-skills/plans/chat-skills-environments/` の Step 1
- [x] `ai-chat-apps` は Codex・Copilot・Cursor 向けの `ai-tools-knowledge` から外れ、これらのツールには届かなくなった。要望が出たら `chat-apps-knowledge` にマニフェストを足す（Step 3） → 報告のみ
- [x] `skill-tools` で `ai-chat-apps`・`french` を入れたプロジェクトは自動で追従しない。`ai-chat-apps` は `skill-tools skills remove <旧 ID>` のあと、新しい ID（`chat-skills/_plugin/chat-apps-knowledge/skills/ai-chat-apps/SKILL.md`）で入れ直す。`french` は届け方が決まるまで `skill-tools` からは入れられない（Step 3） → 報告のみ（この端末のグローバルとこのリポジトリには入っていない）。`french` の届け方は別のプランへ: `chat-skills/plans/chat-skills-environments/` の Step 4
- [x] `upstream-docs-sync` の `ai-chat-apps` の前回値（gitignore 済みの `state/`）は、ファイル名がパス由来なので、ほかの端末では次回が初回扱いになる。この端末の分は改名済み（Step 3） → 報告のみ
- [x] `.github/workflows/skill-site.yml` の `paths` に `agent-compat` が無い。そのポインタだけの更新では公開サイトが作り直されない（以前から。Step 3 で気づいた） → このプランで対応（`paths` に `agent-compat` を足した）
- [x] `just skills-site-check` の通しの確認は未実施（この端末に `OPENROUTER_API_KEY` が無い）。push 後に CI の Skill site で確かめる（Step 3） → 報告のみ（push はユーザーの指示があってから）
- [x] push するときは、`chat-skills` と `skills` をアンブレラより先にする（Step 3） → 報告のみ

## 完了記録

- **完了範囲**: 公開リポジトリ `fdshg693/AI-chat-skills` を作り、サブモジュール `chat-skills/` としてつないだ。`ai-chat-apps` を `_plugin/chat-apps-knowledge/` へ、`french` を `skills/` へ移し、登録・生成物・フック・保守スクリプト・文書を直した。
- **検証結果**: `ai-chat-apps` の `search`・`fetch` が新しい場所で動いた。古いパスへの参照は、過去の記録（`auto_refactor` の `decisions.jsonl`）のほかに残っていない。公開サイトは、埋め込みを省いたカタログ・ZIP の生成とテスト 42 件まで確かめた。`just skills-site-check` の通しは未実施。
- **計画との差分**: 公開サイトの確認方法と、触るファイルの追加（[Step 3](03-move-skills.md) の「実行中に判明した変更」）。最後のステップで `skill-site.yml` の `paths` も直した。
